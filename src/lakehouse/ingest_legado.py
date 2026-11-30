"""Etapa 1 - Envia o Excel original para a camada Legado.

Simula o "sistema financeiro de origem": o arquivo é copiado SEM nenhuma
transformação. Como o bucket tem versionamento ativo, cada novo envio gera
uma nova versão do objeto, preservando o histórico.
"""

import hashlib
import logging
from pathlib import Path

from lakehouse.aws import client, setup_logging
from lakehouse.config import LEGADO_FILE_NAME, ROOT_DIR, Settings, load_settings

log = logging.getLogger("lakehouse.legado")

LOCAL_FILE = ROOT_DIR / "data" / "legado" / LEGADO_FILE_NAME


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def run(settings: Settings, local_file: Path = LOCAL_FILE) -> str:
    if not local_file.exists():
        raise SystemExit(f"Arquivo legado não encontrado: {local_file}")
    s3 = client("s3", settings)
    key = settings.legado_prefix + LEGADO_FILE_NAME
    checksum = md5(local_file)
    s3.upload_file(
        str(local_file),
        settings.bucket,
        key,
        ExtraArgs={"Metadata": {"md5": checksum, "origem": "sistema-financeiro-legado"}},
    )
    log.info("Legado enviado: s3://%s/%s (md5=%s)", settings.bucket, key, checksum)
    return key


if __name__ == "__main__":
    setup_logging()
    run(load_settings())
