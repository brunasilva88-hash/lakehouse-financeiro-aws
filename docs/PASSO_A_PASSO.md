# Passo a passo de execução – Lakehouse Financeiro na AWS

Este guia leva você do zero até os 4 indicadores prontos no Athena, com o pipeline
rodando automaticamente pelo GitHub Actions. Tempo estimado: **1h30 a 2h** na primeira vez.

Os comandos estão em **PowerShell (Windows)**. No Mac/Linux, a diferença está indicada
ao lado de cada comando.

---

## Visão geral do que você vai fazer

| Parte | O quê | Onde |
|------:|-------|------|
| 0 | Instalar as ferramentas | Seu computador |
| 1 | Preparar o projeto e rodar o CI local | Seu computador |
| 2 | Criar bucket, role do Glue e usuário do pipeline | Console AWS |
| 3 | Executar o pipeline pela primeira vez | Seu computador → AWS |
| 4 | Conferir os resultados no Athena | Console AWS |
| 5 | Subir o código e configurar o CI/CD | GitHub |
| 6 | Demonstrar o fluxo DataOps (PR → CI → merge → CD) | GitHub |
| 7 | Juntar as evidências para a entrega | — |
| 8 | Desligar tudo para não gerar custo | Console AWS |

---

## Parte 0 – Pré-requisitos

Instale (se ainda não tiver):

1. **Python 3.10 ou superior** – https://www.python.org/downloads/
   No instalador do Windows, marque **"Add python.exe to PATH"**.
2. **Git** – https://git-scm.com/downloads
3. **AWS CLI v2** – https://aws.amazon.com/cli/
4. **VS Code** (recomendado) – https://code.visualstudio.com/
5. Conta no **GitHub** e uma conta **AWS**.

Confira no terminal:

```powershell
python --version
git --version
aws --version
```

> **Usa AWS Academy (Learner Lab)?** Algumas etapas mudam. Elas estão marcadas
> com 🎓 ao longo do guia.

---

## Parte 1 – Preparar o projeto no seu computador

### 1.1 Extrair o projeto

Descompacte `lakehouse-financeiro-aws.zip` em uma pasta sem acentos nem espaços,
por exemplo `C:\projetos\lakehouse-financeiro-aws`. Abra a pasta no VS Code e abra
o terminal (`Ctrl + '`).

### 1.2 Criar o ambiente virtual e instalar as dependências

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt pytest ruff sqlfluff
```

> Se o PowerShell bloquear o `Activate.ps1`, rode uma vez:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

> O PySpark não é instalado aqui de propósito: os testes do Glue Job precisam de
> Java 17 e rodam automaticamente no GitHub Actions. Localmente eles aparecem como
> *skipped*, o que é normal.

### 1.3 Rodar o CI na sua máquina

São as mesmas validações que o GitHub vai rodar:

```powershell
sqlfluff lint sql                    # 1. sintaxe SQL (dialeto Athena)
python ci/validate_standards.py      # 2. padrões de nomenclatura e estrutura
ruff check .                         # 3. qualidade do código Python
pytest -v                            # 4. testes automatizados
```

Resultado esperado: `All Finished!`, `Padrões OK`, `All checks passed!` e os testes
passando. 📸 **Tire print** (evidência de CI).

---

## Parte 2 – Preparar a AWS (console)

Use sempre a mesma região: **us-east-2 (Ohio)**, no canto superior direito do console.

> **Por que Ohio?** Contas criadas no modelo novo da AWS (com "Projetos" no topo do
> console) ficam presas a uma região definida pelo país do cadastro. Para o Brasil
> (e todas as Américas) essa região é **us-east-2**. Em qualquer outra região, uma
> política da própria AWS bloqueia os serviços regionais, como Glue e Athena. Para
> confirmar a sua: https://settings.aws.com → **Project** → **Additional Info** → **Region**.
> Contas antigas ou do AWS Academy podem usar outra região; nesse caso, use a sua em
> todos os lugares onde este guia diz `us-east-2`.

### 2.1 Criar o bucket do Lakehouse

1. Console → **S3** → **Create bucket**.
2. **Bucket name**: um nome único no mundo, só minúsculas, por exemplo
   `lakehouse-financeiro-brunasilva-2026`.
3. Deixe **Block all public access** marcado.
4. Em **Bucket Versioning**, marque **Enable**.
5. **Create bucket**.

Anote o nome: é o seu `LAKEHOUSE_BUCKET`.

> Você não precisa criar as pastas `legado/`, `raw/` etc. O pipeline cria todas
> elas na etapa `bootstrap`.

### 2.2 Criar a role que o Glue vai usar

🎓 **AWS Academy:** pule esta etapa. Use a role já existente **LabRole**. O ARN fica
em IAM → Roles → LabRole e tem o formato `arn:aws:iam::<conta>:role/LabRole`.

1. Console → **IAM** → **Roles** → **Create role**.
2. **Trusted entity**: *AWS service*. **Use case**: **Glue** → Next.
3. Em permissões, marque **AWSGlueServiceRole** → Next.
4. **Role name**: `role-glue-lakehouse-financeiro` → **Create role**.
5. Abra a role criada → **Add permissions** → **Create inline policy** → aba **JSON**.
6. Cole o conteúdo de `iam/glue-job-policy.json`, **trocando `NOME_DO_BUCKET`** pelo
   nome do seu bucket (são 5 ocorrências).
7. Nome da policy: `policy-glue-lakehouse-s3` → **Create policy**.
8. Copie o **ARN** da role (ex.: `arn:aws:iam::123456789012:role/role-glue-lakehouse-financeiro`).
   Esse é o seu `GLUE_ROLE_ARN`.

### 2.3 Criar o usuário técnico do pipeline (CI/CD)

🎓 **AWS Academy:** pule esta etapa. Use as credenciais temporárias do Learner Lab:
**AWS Details** → **AWS CLI: Show**. São 3 valores: `aws_access_key_id`,
`aws_secret_access_key` e `aws_session_token`. Elas **expiram a cada sessão** (cerca de 4h).

1. Console → **IAM** → **Users** → **Create user**.
2. **User name**: `github-actions-lakehouse` (sem acesso ao console) → Next.
3. **Attach policies directly** → não marque nada → Next → **Create user**.
4. Abra o usuário → **Add permissions** → **Create inline policy** → **JSON**.
5. Cole `iam/pipeline-user-policy.json` trocando **`NOME_DO_BUCKET`** e
   **`ID_DA_CONTA`** (o número de 12 dígitos no canto superior direito do console).
6. Nome: `policy-pipeline-lakehouse` → **Create policy**.
7. Aba **Security credentials** → **Create access key** → *Application running
   outside AWS* → **Create**.
8. Guarde o **Access key ID** e a **Secret access key**. A secret só aparece uma vez.

> Esse usuário tem só as permissões que o pipeline precisa (princípio do menor
> privilégio). Isso conta ponto em governança.

### 2.4 Configurar o Athena (uma vez)

1. Console → **Athena** → **Query editor**.
2. Se aparecer o aviso de *query result location*: **Edit settings** →
   `s3://SEU_BUCKET/athena-results/` → **Save**.

---

## Parte 3 – Primeira execução do pipeline (do seu computador)

Rodar uma vez localmente ajuda a ver cada etapa acontecendo. Depois o GitHub
Actions passa a rodar sozinho.

### 3.1 Configurar credenciais e variáveis

No mesmo terminal (com o `.venv` ativo):

```powershell
$env:AWS_ACCESS_KEY_ID="SUA_ACCESS_KEY"
$env:AWS_SECRET_ACCESS_KEY="SUA_SECRET_KEY"
# 🎓 só AWS Academy:
# $env:AWS_SESSION_TOKEN="SEU_SESSION_TOKEN"

$env:AWS_REGION="us-east-2"
$env:LAKEHOUSE_BUCKET="lakehouse-financeiro-brunasilva-2026"
$env:GLUE_ROLE_ARN="arn:aws:iam::123456789012:role/role-glue-lakehouse-financeiro"
$env:PYTHONPATH="src"
```

> Mac/Linux: troque `$env:NOME="valor"` por `export NOME="valor"`.

Confira se a AWS reconhece você:

```powershell
aws sts get-caller-identity
```

### 3.2 Rodar o pipeline completo

```powershell
python -m lakehouse.pipeline
```

O que acontece, em ordem (acompanhe pelos logs):

| Etapa | O que faz | Tempo |
|-------|-----------|-------|
| `BOOTSTRAP` | Ativa versionamento, cria as camadas no S3 e os 3 databases no Glue | segundos |
| `LEGADO` | Envia o Excel original para `legado/financeiro/` | segundos |
| `RAW` | Separa as 4 abas em CSV em `raw/<entidade>/ingestao_ts=.../` e grava o manifesto | ~10 s |
| `GLUE` | Publica o script, cria o Glue Job e executa Raw → Trusted (Parquet) | 2 a 4 min |
| `CATALOG` | Cria as tabelas Raw e Trusted no Glue Data Catalog e carrega as partições | ~1 min |
| `CURATED` | Recria os 4 indicadores via CTAS | ~30 s |
| `QUALITY` | Roda as 6 checagens de reconciliação | ~30 s |

No final, a última linha do log deve ser:

```
Pipeline finalizado com sucesso (carga 2026...Z)
```

📸 **Tire print** do terminal.

> **Deu erro no meio?** Corrija e recomece da etapa que falhou, sem refazer tudo:
> `python -m lakehouse.pipeline --from curated`
> Para recomeçar do Glue, informe a carga que já existe:
> `python -m lakehouse.pipeline --from glue --ingestao-ts 20261129T164517Z`
> O timestamp aparece no log da etapa RAW.

### 3.3 Conferir no console

- **S3** → seu bucket: as pastas `legado/`, `raw/`, `trusted/`, `curated/`. 📸
- **S3** → `raw/_controle/ingestao_ts=.../manifest.json`: o registro de auditoria da
  carga (md5 do arquivo, linhas por aba, commit do Git). 📸
- **Glue** → **Job run monitoring**: lista de execuções do `job_financeiro_raw_to_trusted`
  com status *Succeeded*. 📸 (Alternativa: **Visual ETL/Notebooks** → *Your jobs* →
  o job → aba **Runs**.)
- **Glue** → **Catalog explorer** → **AWSDataCatalog** → **Databases**: `db_financeiro_raw`,
  `db_financeiro_trusted` e `db_financeiro_curated` com as tabelas. 📸

---

## Parte 4 – Conferir os resultados no Athena

No **Athena → Query editor**, rode cada consulta e compare com
`docs/RESULTADOS_ESPERADOS.md`:

```sql
-- Indicador 1
SELECT fornecedor, total_pagamento
FROM db_financeiro_curated.ind_total_pagamento_fornecedor
ORDER BY total_pagamento DESC
LIMIT 10;

-- Indicador 2
SELECT estado, total_recebimento
FROM db_financeiro_curated.ind_total_recebimento_estado
ORDER BY total_recebimento DESC;

-- Indicador 3
SELECT cidade, estado, qtd_recebimentos_em_dia
FROM db_financeiro_curated.ind_qtd_recebimento_em_dia_cidade
ORDER BY qtd_recebimentos_em_dia DESC;

-- Indicador 4
SELECT estado, qtd_pagamentos_em_atraso
FROM db_financeiro_curated.ind_qtd_pagamento_atraso_estado
ORDER BY qtd_pagamentos_em_atraso DESC;
```

📸 **Tire print** de cada indicador (são as evidências principais do trabalho).

Para mostrar o histórico versionado da Raw:

```sql
SELECT ingestao_ts, COUNT(*) AS linhas
FROM db_financeiro_raw.raw_pagamentos
GROUP BY ingestao_ts
ORDER BY ingestao_ts;
```

---

## Parte 5 – GitHub e CI/CD

### 5.1 Criar o repositório e subir o código

1. No GitHub: **New repository** → nome `lakehouse-financeiro-aws` → **Private**
   ou Public → **sem** README → **Create**.
2. No terminal, dentro da pasta do projeto:

```powershell
git init
git add .
git commit -m "feat: estrutura inicial do lakehouse financeiro"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/lakehouse-financeiro-aws.git
git push -u origin main
```

> Troque `SEU_USUARIO` pelo seu usuário do GitHub **antes** de rodar. Se já rodou com
> o texto de exemplo, corrija com
> `git remote set-url origin https://github.com/SEU_USUARIO_REAL/lakehouse-financeiro-aws.git`
> e rode o `git push` de novo. Confira com `git log --oneline`: precisa aparecer
> `(HEAD -> main, origin/main)`.

> O `.gitignore` já impede que `.venv` e arquivos temporários subam.
> **Nunca** coloque chaves da AWS em arquivos do repositório.

### 5.2 Cadastrar segredos e variáveis

No repositório: **Settings** → **Secrets and variables** → **Actions**.

Aba **Secrets** → **New repository secret**:

| Nome | Valor |
|------|-------|
| `AWS_ACCESS_KEY_ID` | Access key do usuário `github-actions-lakehouse` |
| `AWS_SECRET_ACCESS_KEY` | Secret key correspondente |
| `AWS_SESSION_TOKEN` | 🎓 só AWS Academy (atualize a cada sessão do lab) |

Aba **Variables** → **New repository variable**:

| Nome | Valor |
|------|-------|
| `LAKEHOUSE_BUCKET` | nome do seu bucket |
| `AWS_REGION` | `us-east-2` |
| `GLUE_ROLE_ARN` | ARN da role do Glue (ou da LabRole 🎓) |

### 5.3 Proteger a branch `main` (deploy controlado)

**Settings** → **Rules** → **Rulesets** → **New ruleset** → **New branch ruleset**:

- **Ruleset name**: `protecao-main` · **Enforcement status**: **Active** · Bypass list vazia
- **Target branches** → **Add target** → **Include default branch**
- Marque **Require a pull request before merging** (approvals = 0) e
  **Require status checks to pass** → **Add checks** → `validar`
- **Create**

A partir daí, nada entra na `main` sem PR e sem o CI verde. Em repositório
**privado** de conta gratuita, rulesets não são aplicados; deixe o repositório
público (os secrets continuam ocultos).

> Opcional: em **Settings** → **Environments** → `producao` (criado no primeiro deploy)
> → **Required reviewers**, você também pode exigir aprovação manual antes de cada deploy.

### 5.4 Rodar o CD pela primeira vez

O push da etapa 5.1 já disparou o CD, mas ele falhou porque os segredos ainda não
existiam. Rode de novo:

**Actions** → **CD - Deploy e Execução do Lakehouse** → **Run workflow** →
etapa `bootstrap` → **Run workflow**.

Você vai ver dois jobs: **ci / validar** (as 4 validações) e **deploy** (o pipeline
completo). 📸 **Tire print** da execução verde, com as etapas abertas.

---

## Parte 6 – Demonstrar o fluxo DataOps

Esta parte mostra que o processo é **versionado, validado e auditável**.

### 6.1 Uma mudança que passa no CI

```powershell
git checkout -b feature/ajuste-indicador-1
```

Faça uma alteração real ou pequena, por exemplo um comentário a mais em
`sql/curated/01_ind_total_pagamento_fornecedor.sql`. Depois:

```powershell
git add .
git commit -m "docs: detalha regra do indicador 1"
git push -u origin feature/ajuste-indicador-1
```

> Mudanças só em `docs/` ou arquivos `.md` passam pelo CI no PR, mas **não** disparam
> o CD depois do merge (não há o que reprocessar).

No GitHub: **Compare & pull request** → **Create pull request**. O **CI** roda
sozinho no PR. 📸 Depois clique em **Merge**. O **CD** roda e atualiza as
tabelas analíticas. 📸

### 6.2 Uma mudança que o CI bloqueia (evidência forte)

Em uma nova branch, troque a lista de colunas de um CTAS por `SELECT *` (ou renomeie
um arquivo para `IndicadorNovo.sql`) e abra um PR. O CI **falha** com a mensagem
`SELECT * não é permitido` ou `nome fora do padrão`. 📸 Feche o PR sem fazer merge.

### 6.3 Reprocessamento previsível

Rode o CD manualmente de novo. Uma nova carga aparece na Raw (novo `ingestao_ts`),
as anteriores continuam intactas e os indicadores são recriados com os mesmos
números. Rode de novo a consulta da Parte 4 sobre `raw_pagamentos` e você verá duas
cargas. 📸

---

## Parte 7 – Checklist de evidências para a entrega

| Entregável exigido | Evidência |
|--------------------|-----------|
| Estrutura completa do Lakehouse no S3 | Print do bucket com `legado/`, `raw/`, `trusted/`, `curated/` e das partições |
| Pipelines de ingestão e transformação | `src/lakehouse/*.py`, `glue/jobs/raw_to_trusted.py` + print do Glue Job *Succeeded* |
| Scripts SQL de CTAS versionados | Pasta `sql/curated/` + histórico de commits no GitHub |
| Catálogo de dados no Glue | Print dos 3 databases e das tabelas |
| Produtos analíticos Curated | Prints das 4 consultas no Athena |
| CI/CD | Prints do CI no PR (verde e o bloqueado) e do CD verde |
| Documentação técnica | `README.md` + pasta `docs/` |

---

## Parte 8 – Custos e limpeza

Custo estimado por execução completa: **menos de US$ 0,10**. A maior parte é o Glue:
2 workers por cerca de 3 minutos. Athena e S3 custam centavos para este volume.

Depois da avaliação, para zerar os custos:

1. **Glue** → **Visual ETL/Notebooks** → *Your jobs* → marque `job_financeiro_raw_to_trusted`
   → **Actions** → **Delete job(s)**.
2. **Glue** → **Catalog explorer** → **Databases** → apague os 3 databases `db_financeiro_*`
   (as tabelas são apagadas junto).
3. **S3** → bucket → **Empty**. Como o versionamento está ativo, confirme a remoção
   de todas as versões. Depois → **Delete**.
4. **IAM** → **Usuários** → `github-actions-lakehouse` → desative/exclua a chave de acesso
   e depois **Excluir** o usuário. **IAM** → **Funções** → `role-glue-lakehouse-financeiro` → **Excluir**.
5. **GitHub** → **Settings** → **Secrets and variables** → **Actions** → apague os 2 secrets
   (a chave já não vale, mas é boa prática).

🎓 No AWS Academy, basta encerrar o lab.

---

## Problemas comuns

| Sintoma | Causa provável | Solução |
|---------|----------------|---------|
| `Variáveis de ambiente obrigatórias ausentes` | Faltou o `$env:LAKEHOUSE_BUCKET` | Refaça a 3.1 no mesmo terminal |
| `ModuleNotFoundError: lakehouse` | Faltou o `PYTHONPATH` | `$env:PYTHONPATH="src"` |
| `NoSuchBucket` / `403` no head_bucket | Nome do bucket ou região errados | Confira `LAKEHOUSE_BUCKET` e `AWS_REGION` |
| `AccessDenied ... iam:PassRole` | Policy do usuário sem o ARN certo da role | Revise `ID_DA_CONTA` e o nome da role na 2.3 |
| Glue Job `FAILED` com `AccessDenied` em S3 | Policy da role com `NOME_DO_BUCKET` não trocado | Revise a 2.2, passo 6 |
| `Carga já existe e a Raw é imutável` | Reexecução no mesmo segundo | Basta rodar de novo (novo timestamp) |
| `HIVE_PARTITION_SCHEMA_MISMATCH` no Athena | Tabela antiga com outro schema | `DROP TABLE` da tabela Trusted e rode `--from catalog` |
| 🎓 `ExpiredToken` no GitHub Actions | Sessão do Learner Lab expirou | Atualize os 3 secrets com as credenciais novas |
| Aviso de versão do Glue no console | AWS descontinuando versões antigas | Troque `"GlueVersion": "4.0"` por `"5.0"` em `src/lakehouse/run_glue.py` |
| `InvalidClientTokenId` no `aws sts get-caller-identity` | Chave colada errada ou texto de exemplo (`SUA_ACCESS_KEY`) | `echo $env:AWS_ACCESS_KEY_ID` deve mostrar `AKIA...`; cole de novo a partir do .csv |
| `AccessDenied ... with an explicit deny in a service control policy` | Região diferente da região do projeto da conta | Use `us-east-2` (veja a nota da Parte 2) |
| `Cross-account pass role is not allowed` | `GLUE_ROLE_ARN` com o número de conta de exemplo | Use o ARN real da role (12 dígitos da sua conta) |
| Glue `AccessDenied` em `s3:PutObject` no `trusted_$folder$` | Ao sobrescrever, o Spark cria um marcador de pasta na raiz do bucket | Na policy da role use `trusted*` (sem a barra), como em `iam/glue-job-policy.json` |
| Aba **Actions** do GitHub mostra "Get started with GitHub Actions" | O código (com `.github/workflows`) ainda não foi enviado | Confira `git remote -v` e rode `git push -u origin main` |
| `ModuleNotFoundError` / termo `python` não reconhecido no Windows | Python sem PATH ou alias da Microsoft Store | Reinstale marcando *Add python.exe to PATH* ou desligue os *Aliases de execução de aplicativo* |
