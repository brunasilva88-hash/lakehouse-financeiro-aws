"""Funções utilitárias de acesso à AWS (S3, Athena, Glue)."""

import logging
import time
from pathlib import Path

import boto3

from lakehouse.config import ROOT_DIR, Settings

log = logging.getLogger("lakehouse")


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def client(service: str, settings: Settings):
    return boto3.client(service, region_name=settings.region)


def s3_prefix_has_objects(s3, bucket: str, prefix: str) -> bool:
    resp = s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=1)
    return resp.get("KeyCount", 0) > 0


def s3_delete_prefix(s3, bucket: str, prefix: str) -> int:
    """Apaga todos os objetos sob um prefixo (usado antes de recriar CTAS)."""
    if not prefix.endswith("/"):
        raise ValueError("Prefixo deve terminar com '/' para evitar apagar demais")
    deleted = 0
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        objs = [{"Key": o["Key"]} for o in page.get("Contents", [])]
        if objs:
            s3.delete_objects(Bucket=bucket, Delete={"Objects": objs})
            deleted += len(objs)
    return deleted


def render_sql(path: Path, settings: Settings) -> str:
    """Lê um arquivo .sql versionado e substitui os parâmetros {{ bucket }}."""
    sql = path.read_text(encoding="utf-8")
    sql = sql.replace("{{ bucket }}", settings.bucket)
    # Remove linhas de comentário: o Athena rejeita algumas DDLs que começam com "--"
    sql = "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--"))
    # Athena executa uma instrução por chamada: remove ';' final
    return sql.strip().rstrip(";").strip()


def run_athena(sql: str, settings: Settings, label: str = "") -> list[list[str]]:
    """Executa uma query no Athena, espera terminar e devolve as linhas."""
    athena = client("athena", settings)
    qid = athena.start_query_execution(
        QueryString=sql,
        WorkGroup=settings.athena_workgroup,
        ResultConfiguration={"OutputLocation": settings.athena_output},
    )["QueryExecutionId"]
    log.info("Athena [%s] iniciada: %s", label, qid)
    while True:
        status = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]["Status"]
        state = status["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(2)
    if state != "SUCCEEDED":
        raise RuntimeError(
            f"Athena [{label}] terminou com {state}: {status.get('StateChangeReason')}"
        )
    log.info("Athena [%s] OK", label)
    rows: list[list[str]] = []
    paginator = athena.get_paginator("get_query_results")
    for page in paginator.paginate(QueryExecutionId=qid):
        for r in page["ResultSet"]["Rows"]:
            rows.append([c.get("VarCharValue", "") for c in r["Data"]])
    return rows


def sql_files(folder: str) -> list[Path]:
    return sorted((ROOT_DIR / "sql" / folder).glob("*.sql"))
