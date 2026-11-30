# Dicionário de Dados

## Origem – `Base_Financeiro.xlsx`

| Aba | Tipo | Linhas | Chave |
|-----|------|-------:|-------|
| Cliente | Dimensão | 5.580 | CodigoCliente |
| Fornecedor | Dimensão | 4.788 | CodigoFornecedor |
| Pagamentos | Fato | 23.737 | CodigoFornecedor + NumeroTitulo + DataVencimento |
| Recebimentos | Fato | 37.934 | CodigoCliente + NumeroTitulo + DataVencimento |

Período dos movimentos: jan/2017 a mai/2019.

Achados de qualidade tratados no pipeline:

- Códigos de cliente aparecem como número em uma aba e como texto na outra. Na
  Trusted são padronizados como texto, sem espaços e em maiúsculas.
- A aba de localidade descrita no enunciado não existe como aba própria. Cidade e UF
  vêm em Cliente e Fornecedor e viram a `dim_localidade`.
- A coluna `UF` traz o nome do estado por extenso. Na Trusted vira `estado`, e a
  sigla é derivada em `sigla_uf`.
- 60 pagamentos e 3 recebimentos referenciam códigos sem cadastro. Eles são mantidos
  e classificados como `NAO IDENTIFICADO` nos indicadores.
- 113 pagamentos e 186 recebimentos têm valor ≤ 0 (possíveis estornos/ajustes). São
  mantidos, como na origem.
- `DiasAtraso` foi conferido contra `DataMovimento − DataVencimento`: 100% consistente.

## Raw – `db_financeiro_raw`

`raw_cliente`, `raw_fornecedor`, `raw_pagamentos`, `raw_recebimentos`: mesmas
colunas da planilha (nomes em minúsculas, todas `STRING`), mais:

| Coluna | Descrição |
|--------|-----------|
| `meta_arquivo_origem` | Caminho S3 do Excel de onde a linha veio |
| `meta_ingestao_ts` | Timestamp da carga |
| `ingestao_ts` (partição) | Timestamp da carga (uma partição por execução) |

## Trusted – `db_financeiro_trusted`

### dim_cliente
| Coluna | Tipo | Origem / regra |
|--------|------|----------------|
| cod_cliente | STRING | CodigoCliente (trim, maiúsculas) |
| razao_social | STRING | RazaoSocial |
| nome_fantasia | STRING | NomeFantasia |
| tipo_pessoa | STRING | TipoPessoa |
| tipo_cliente | STRING | TipoCliente |
| cidade | STRING | Municipio (maiúsculas) |
| estado | STRING | UF (maiúsculas) |
| segmento | STRING | Segmento |
| sigla_uf | STRING | Derivada de `estado` |

### dim_fornecedor
| Coluna | Tipo | Origem / regra |
|--------|------|----------------|
| cod_fornecedor | STRING | CodigoFornecedor (trim, maiúsculas) |
| razao_social | STRING | RazaoSocial |
| nome_fantasia | STRING | NomeFantasia |
| tipo_fornecedor | STRING | TipoFornecedor |
| tipo_pessoa | STRING | TipoPessoa |
| cidade | STRING | Municipio |
| estado | STRING | UF |
| sigla_uf | STRING | Derivada de `estado` |

### dim_localidade
| Coluna | Tipo | Regra |
|--------|------|-------|
| id_localidade | BIGINT | Hash de estado + cidade |
| estado | STRING | Distintos de cliente e fornecedor |
| sigla_uf | STRING | |
| cidade | STRING | |

### fato_pagamentos / fato_recebimentos
| Coluna | Tipo | Origem / regra |
|--------|------|----------------|
| cod_fornecedor / cod_cliente | STRING | Chave da dimensão |
| numero_titulo | STRING | NumeroTitulo |
| data_emissao | DATE | DataEmissao |
| data_vencimento | DATE | DataVencimento |
| data_movimento | DATE | DataMovimento (data do pagamento/recebimento) |
| valor_movimento | DECIMAL(18,3) | ValorMovimento (precisão da origem) |
| prazo_dias | INT | PrazoPagamento / PrazoRecebimento |
| dias_atraso | INT | DiasAtraso |
| dias_antecipado | INT | DiasAntecipado |
| flag_em_atraso | BOOLEAN | `dias_atraso > 0` |
| flag_em_dia | BOOLEAN | `dias_atraso = 0` |
| ano_movimento (partição) | INT | Ano de `data_movimento` |
| mes_movimento (partição) | INT | Mês de `data_movimento` |

## Curated – `db_financeiro_curated`

Todas as tabelas têm `dt_processamento` (TIMESTAMP da execução do CTAS).

| Tabela | Colunas |
|--------|---------|
| ind_total_pagamento_fornecedor | cod_fornecedor, fornecedor, estado, qtd_pagamentos, total_pagamento DECIMAL(18,2) |
| ind_total_recebimento_estado | estado, sigla_uf, qtd_recebimentos, total_recebimento DECIMAL(18,2) |
| ind_qtd_recebimento_em_dia_cidade | cidade, estado, qtd_recebimentos_em_dia |
| ind_qtd_pagamento_atraso_estado | estado, sigla_uf, qtd_pagamentos_em_atraso |
