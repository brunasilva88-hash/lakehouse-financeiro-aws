# Lakehouse Financeiro na AWS – DataOps e CI/CD

Projeto acadêmico: um Lakehouse financeiro corporativo na AWS que integra dados de
uma planilha legada (`Base_Financeiro.xlsx`), padroniza e governa esses dados e os
disponibiliza como **produtos de dados analíticos** no Amazon Athena. Todo o
processo é versionado no Git e automatizado por CI/CD.

➡️ **Para executar, siga o [Passo a passo](docs/PASSO_A_PASSO.md).**

---

## Arquitetura

```mermaid
flowchart LR
    subgraph GIT[GitHub]
        C[Commit / PR] --> CI[CI: sqlfluff, padrões, ruff, pytest]
        CI -->|merge na main| CD[CD: pipeline]
    end
    X[(Base_Financeiro.xlsx)] --> L
    subgraph S3[Amazon S3 - bucket do Lakehouse]
        L[legado/<br/>Excel original] --> R[raw/<br/>CSV por aba<br/>ingestao_ts=...]
        R --> T[trusted/<br/>Parquet<br/>dim_* e fato_*]
        T --> K[curated/<br/>ind_* via CTAS]
    end
    CD -. Python/boto3 .-> L
    CD -. Python/boto3 .-> R
    CD -. AWS Glue Job Spark .-> T
    CD -. Athena CTAS .-> K
    T --- GC[(Glue Data Catalog)]
    K --- GC
    GC --> A[Amazon Athena<br/>BI / Analytics]
```

| Serviço | Papel no projeto |
|---------|------------------|
| Amazon S3 | Armazenamento das 4 camadas, com versionamento e acesso público bloqueado |
| AWS Glue (Job Spark) | Processamento Raw → Trusted |
| AWS Glue Data Catalog | Catálogo: databases `db_financeiro_raw`, `_trusted`, `_curated` |
| Amazon Athena | DDL das tabelas, CTAS dos indicadores e checagens de qualidade |
| AWS IAM | Role do Glue e usuário técnico do pipeline com privilégio mínimo (`iam/`) |
| GitHub + GitHub Actions | Versionamento, CI (`ci.yml`) e CD (`cd.yml`) |

## Camadas

| Camada | Local no S3 | Formato | Regras |
|--------|-------------|---------|--------|
| **Legado** | `legado/financeiro/Base_Financeiro.xlsx` | Excel | Arquivo original, sem transformação. O versionamento do bucket guarda cada envio |
| **Raw** | `raw/<entidade>/ingestao_ts=<AAAAMMDDTHHMMSSZ>/` | CSV | Dados brutos (tudo texto), 1 partição por carga, **imutável**: o script recusa sobrescrever. Manifesto de auditoria em `raw/_controle/` |
| **Trusted** | `trusted/<tabela>/` | Parquet (Snappy) | Colunas em snake_case, tipos convertidos, textos padronizados, fatos separados de dimensões, fatos particionados por `ano_movimento`/`mes_movimento` |
| **Curated** | `curated/<indicador>/` | Parquet (CTAS) | Produtos de dados prontos para BI |

### Modelo da Trusted

- `dim_cliente`, `dim_fornecedor`: 1 linha por código, com `sigla_uf` derivada.
- `dim_localidade`: Estado/Cidade. A planilha **não tem** uma aba própria de
  localidade: cidade e UF vêm dentro das abas Cliente e Fornecedor. A dimensão é
  derivada das duas.
- `fato_pagamentos` e `fato_recebimentos`: com as flags `flag_em_dia` e `flag_em_atraso`.

Detalhes de cada coluna: [docs/DICIONARIO_DADOS.md](docs/DICIONARIO_DADOS.md).

## Produtos analíticos (Curated)

| # | Tabela | Métrica | Dimensão | Regra |
|---|--------|---------|----------|-------|
| 1 | `ind_total_pagamento_fornecedor` | `total_pagamento` | Fornecedor | `SUM(valor_movimento)` dos pagamentos |
| 2 | `ind_total_recebimento_estado` | `total_recebimento` | Estado (do cliente) | `SUM(valor_movimento)` dos recebimentos |
| 3 | `ind_qtd_recebimento_em_dia_cidade` | `qtd_recebimentos_em_dia` | Cidade (do cliente) | Em dia = `dias_atraso = 0` (no vencimento ou antecipado) |
| 4 | `ind_qtd_pagamento_atraso_estado` | `qtd_pagamentos_em_atraso` | Estado (do fornecedor) | Em atraso = `dias_atraso > 0` |

Títulos sem cadastro na dimensão (60 pagamentos e 3 recebimentos) **não são
descartados**: entram como `NAO IDENTIFICADO`, para que os totais batam com a
origem. Valores esperados: [docs/RESULTADOS_ESPERADOS.md](docs/RESULTADOS_ESPERADOS.md).

## DataOps e CI/CD

**CI** (todo Pull Request, e antes de todo deploy):

1. **Sintaxe SQL**: `sqlfluff lint sql` (dialeto Athena)
2. **Padrões de nomenclatura e estrutura**: `ci/validate_standards.py`. Verifica nomes
   de arquivos por camada, uma instrução por arquivo, comentário de cabeçalho, nome da
   tabela igual ao do arquivo, CTAS em Parquet no local certo, proibição de `SELECT *`
   e de bucket fixo no código
3. **Código Python**: `ruff`
4. **Testes**: `pytest`. Testa a ingestão e roda as transformações do Glue Job em
   PySpark 3.3.2, a mesma versão do Glue 4.0, sobre a planilha real

**CD** (merge na `main` ou disparo manual) executa `python -m lakehouse.pipeline`:

```
bootstrap → legado → raw → glue → catalog → curated → quality
```

- **Idempotente e reexecutável**: bootstrap, Glue Job, DDL e CTAS podem rodar de novo
  sem efeitos colaterais. É possível recomeçar de qualquer etapa (`--from`).
- **Rastreável**: cada carga tem um manifesto com md5 do arquivo de origem, linhas
  por aba, commit e autor. Os logs ficam no GitHub Actions e no CloudWatch.
- **Qualidade como portão**: o Glue Job falha se houver chave nula ou data
  inválida. Ao final, 6 checagens SQL (`sql/quality/`) reconciliam Raw × Trusted ×
  Curated e a integridade referencial. Se alguma falhar, o pipeline falha.
- **Deploy controlado**: `concurrency` impede execuções simultâneas e o environment
  `producao` permite exigir aprovação manual.

## Estrutura do repositório

```
├── .github/workflows/   ci.yml (validação) e cd.yml (deploy + execução)
├── ci/                  validate_standards.py (padrões de nomenclatura/estrutura)
├── data/legado/         Base_Financeiro.xlsx (sistema de origem simulado)
├── docs/                passo a passo, dicionário de dados, resultados esperados
├── glue/jobs/           raw_to_trusted.py (Glue Job Spark)
├── iam/                 policies de privilégio mínimo (Glue e pipeline)
├── sql/
│   ├── raw/             DDL das tabelas Raw (CSV, particionadas por carga)
│   ├── trusted/         DDL das tabelas Trusted (Parquet)
│   ├── curated/         CTAS dos 4 indicadores
│   └── quality/         checagens de reconciliação
├── src/lakehouse/       orquestração: bootstrap, ingestão, Glue, Athena, pipeline
└── tests/               testes automatizados
```

## Execução rápida (depois de configurado)

```powershell
$env:PYTHONPATH="src"; $env:LAKEHOUSE_BUCKET="..."; $env:GLUE_ROLE_ARN="..."
python -m lakehouse.pipeline                    # tudo
python -m lakehouse.pipeline --from curated     # só recriar indicadores
```
