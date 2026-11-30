"""Configuração central do Lakehouse.

Todos os valores vêm de variáveis de ambiente, para que o mesmo código rode
na máquina local e no GitHub Actions sem alteração.
"""

import os
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]

# Nomes fixos (padrão de nomenclatura do projeto)
DB_RAW = "db_financeiro_raw"
DB_TRUSTED = "db_financeiro_trusted"
DB_CURATED = "db_financeiro_curated"

GLUE_JOB_NAME = "job_financeiro_raw_to_trusted"

# Abas da planilha -> nome da entidade no Lakehouse
SHEETS = {
    "Cliente": "cliente",
    "Fornecedor": "fornecedor",
    "Pagamentos": "pagamentos",
    "Recebimentos": "recebimentos",
}

LEGADO_FILE_NAME = "Base_Financeiro.xlsx"


@dataclass(frozen=True)
class Settings:
    bucket: str
    region: str
    glue_role_arn: str
    athena_workgroup: str

    @property
    def legado_prefix(self) -> str:
        return "legado/financeiro/"

    @property
    def raw_prefix(self) -> str:
        return "raw/"

    @property
    def trusted_prefix(self) -> str:
        return "trusted/"

    @property
    def curated_prefix(self) -> str:
        return "curated/"

    @property
    def athena_output(self) -> str:
        return f"s3://{self.bucket}/athena-results/"

    @property
    def glue_script_key(self) -> str:
        return "scripts/glue/raw_to_trusted.py"


def load_settings() -> Settings:
    missing = [v for v in ("LAKEHOUSE_BUCKET",) if not os.getenv(v)]
    if missing:
        raise SystemExit(
            f"Variáveis de ambiente obrigatórias ausentes: {', '.join(missing)}. "
            "Veja docs/PASSO_A_PASSO.md (etapa de configuração)."
        )
    return Settings(
        bucket=os.environ["LAKEHOUSE_BUCKET"],
        region=os.getenv("AWS_REGION", "us-east-1"),
        glue_role_arn=os.getenv("GLUE_ROLE_ARN", ""),
        athena_workgroup=os.getenv("ATHENA_WORKGROUP", "primary"),
    )
