"""Etapa 0 - Prepara a infraestrutura de forma idempotente.

- Ativa versionamento e bloqueio de acesso público no bucket
- Cria os "diretórios" das camadas no S3
- Cria os databases no Glue Data Catalog

Pode ser executado quantas vezes quiser: não duplica nada.
"""

import logging

from lakehouse.aws import client, setup_logging
from lakehouse.config import DB_CURATED, DB_RAW, DB_TRUSTED, Settings, load_settings

log = logging.getLogger("lakehouse.bootstrap")

LAYERS = ["legado/", "raw/", "trusted/", "curated/", "athena-results/", "scripts/"]


def run(settings: Settings) -> None:
    s3 = client("s3", settings)
    glue = client("glue", settings)

    s3.head_bucket(Bucket=settings.bucket)  # falha cedo se o bucket não existir
    s3.put_bucket_versioning(Bucket=settings.bucket, VersioningConfiguration={"Status": "Enabled"})
    s3.put_public_access_block(
        Bucket=settings.bucket,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        },
    )
    for layer in LAYERS:
        s3.put_object(Bucket=settings.bucket, Key=layer)
    log.info("Bucket %s pronto (versionamento ativo, camadas criadas)", settings.bucket)

    for db, desc in [
        (DB_RAW, "Camada Raw - dados brutos, imutáveis, versionados por timestamp"),
        (DB_TRUSTED, "Camada Trusted - dados padronizados em Parquet"),
        (DB_CURATED, "Camada Curated - produtos de dados (CTAS)"),
    ]:
        try:
            glue.create_database(DatabaseInput={"Name": db, "Description": desc})
            log.info("Database %s criado", db)
        except glue.exceptions.AlreadyExistsException:
            log.info("Database %s já existe", db)


if __name__ == "__main__":
    setup_logging()
    run(load_settings())
