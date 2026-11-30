"""Etapas 4, 5 e 6 - Catálogo, CTAS e qualidade (Amazon Athena).

- catalog : registra tabelas Raw e Trusted no Glue Data Catalog (DDL versionada)
            e carrega as partições (MSCK REPAIR)
- curated : recria os produtos de dados via CTAS (DROP + limpeza do S3 + CTAS)
- quality : roda as checagens de reconciliação; falha o pipeline se algo divergir
"""

import logging
import re
import sys

from lakehouse.aws import (
    client,
    render_sql,
    run_athena,
    s3_delete_prefix,
    setup_logging,
    sql_files,
)
from lakehouse.config import DB_RAW, DB_TRUSTED, Settings, load_settings

log = logging.getLogger("lakehouse.sql")

CTAS_TABLE = re.compile(r"create\s+table\s+(\w+)\.(\w+)", re.IGNORECASE)


def run_catalog(settings: Settings) -> None:
    for folder, db in (("raw", DB_RAW), ("trusted", DB_TRUSTED)):
        for f in sql_files(folder):
            run_athena(render_sql(f, settings), settings, f.name)
            table = f.stem.split("_", 1)[1]
            if "PARTITIONED BY" in f.read_text(encoding="utf-8").upper():
                run_athena(f"MSCK REPAIR TABLE {db}.{table}", settings, f"msck {table}")


def run_curated(settings: Settings) -> None:
    s3 = client("s3", settings)
    for f in sql_files("curated"):
        sql = render_sql(f, settings)
        db, table = CTAS_TABLE.search(sql).groups()
        run_athena(f"DROP TABLE IF EXISTS {db}.{table}", settings, f"drop {table}")
        n = s3_delete_prefix(s3, settings.bucket, f"{settings.curated_prefix}{table}/")
        log.info("Limpos %d arquivos antigos de curated/%s/", n, table)
        run_athena(sql, settings, f.name)


def run_quality(settings: Settings) -> None:
    """Cada arquivo de qualidade retorna uma linha com a coluna 'ok' (true/false)."""
    failures = []
    for f in sql_files("quality"):
        rows = run_athena(render_sql(f, settings), settings, f.name)
        header, values = rows[0], rows[1]
        result = dict(zip(header, values, strict=True))
        log.info("QUALIDADE %s -> %s", f.stem, result)
        if result.get("ok", "").lower() != "true":
            failures.append((f.stem, result))
    if failures:
        raise SystemExit(f"Checagens de qualidade falharam: {failures}")
    log.info("Todas as checagens de qualidade passaram")


STEPS = {"catalog": run_catalog, "curated": run_curated, "quality": run_quality}

if __name__ == "__main__":
    setup_logging()
    if len(sys.argv) != 2 or sys.argv[1] not in STEPS:
        raise SystemExit(f"Uso: python -m lakehouse.run_sql {{{'|'.join(STEPS)}}}")
    STEPS[sys.argv[1]](load_settings())
