"""Etapa 3 - Raw -> Trusted (AWS Glue).

1. Publica o script versionado do job no S3 (deploy)
2. Cria ou atualiza o Glue Job (idempotente)
3. Dispara a execução para a carga INGESTAO_TS e aguarda o fim
"""

import logging
import sys
import time

from lakehouse.aws import client, setup_logging
from lakehouse.config import GLUE_JOB_NAME, ROOT_DIR, Settings, load_settings

log = logging.getLogger("lakehouse.glue")

SCRIPT = ROOT_DIR / "glue" / "jobs" / "raw_to_trusted.py"


def deploy_job(settings: Settings) -> None:
    if not settings.glue_role_arn:
        raise SystemExit("Defina GLUE_ROLE_ARN (role IAM que o Glue vai assumir)")
    s3 = client("s3", settings)
    glue = client("glue", settings)
    s3.upload_file(str(SCRIPT), settings.bucket, settings.glue_script_key)
    job = {
        "Role": settings.glue_role_arn,
        "Command": {
            "Name": "glueetl",
            "ScriptLocation": f"s3://{settings.bucket}/{settings.glue_script_key}",
            "PythonVersion": "3",
        },
        "GlueVersion": "4.0",
        "WorkerType": "G.1X",
        "NumberOfWorkers": 2,
        "Timeout": 30,
        "MaxRetries": 0,
        "DefaultArguments": {
            "--BUCKET": settings.bucket,
            "--job-language": "python",
            "--enable-continuous-cloudwatch-log": "true",
            "--enable-metrics": "true",
            "--TempDir": f"s3://{settings.bucket}/scripts/tmp/",
        },
        "Description": "Lakehouse Financeiro - Raw -> Trusted (deploy via CI/CD)",
    }
    try:
        glue.get_job(JobName=GLUE_JOB_NAME)
        glue.update_job(JobName=GLUE_JOB_NAME, JobUpdate=job)
        log.info("Glue Job %s atualizado", GLUE_JOB_NAME)
    except glue.exceptions.EntityNotFoundException:
        glue.create_job(Name=GLUE_JOB_NAME, **job)
        log.info("Glue Job %s criado", GLUE_JOB_NAME)


def run_job(settings: Settings, ingestao_ts: str) -> None:
    glue = client("glue", settings)
    run_id = glue.start_job_run(JobName=GLUE_JOB_NAME, Arguments={"--INGESTAO_TS": ingestao_ts})[
        "JobRunId"
    ]
    log.info("Glue Job iniciado: run_id=%s carga=%s", run_id, ingestao_ts)
    while True:
        jr = glue.get_job_run(JobName=GLUE_JOB_NAME, RunId=run_id)["JobRun"]
        state = jr["JobRunState"]
        if state in ("SUCCEEDED", "FAILED", "STOPPED", "TIMEOUT", "ERROR"):
            break
        log.info("Glue Job em execução (%s)...", state)
        time.sleep(20)
    if state != "SUCCEEDED":
        raise RuntimeError(f"Glue Job terminou com {state}: {jr.get('ErrorMessage')}")
    log.info("Glue Job concluído em %ss", jr.get("ExecutionTime"))


if __name__ == "__main__":
    setup_logging()
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python -m lakehouse.run_glue <INGESTAO_TS>")
    cfg = load_settings()
    deploy_job(cfg)
    run_job(cfg, sys.argv[1])
