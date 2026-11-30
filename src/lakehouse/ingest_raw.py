"""Etapa 2 - Ingestão Legado -> Raw.

Lê o Excel da camada Legado, separa cada aba em um CSV e grava na Raw em:

    raw/<entidade>/ingestao_ts=<AAAAMMDDTHHMMSSZ>/<entidade>.csv

Regras da camada Raw:
- Dados brutos: colunas e valores exatamente como na origem (tudo como texto)
- Versionamento por timestamp: cada carga ganha uma partição nova
- Imutável: o script se recusa a sobrescrever uma carga existente
- Rastreável: um manifesto JSON registra origem, md5, linhas e commit Git
"""

import hashlib
import io
import json
import logging
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from lakehouse.aws import client, s3_prefix_has_objects, setup_logging
from lakehouse.config import LEGADO_FILE_NAME, SHEETS, Settings, load_settings

log = logging.getLogger("lakehouse.raw")


def new_ingestao_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def extract_sheets(xlsx_path: Path) -> dict[str, pd.DataFrame]:
    """Lê todas as abas esperadas como texto (sem conversão de tipos)."""
    book = pd.read_excel(xlsx_path, sheet_name=None, dtype=str)
    missing = set(SHEETS) - set(book)
    if missing:
        raise ValueError(f"Abas esperadas não encontradas no Excel: {sorted(missing)}")
    return {SHEETS[name]: book[name] for name in SHEETS}


def add_audit_columns(df: pd.DataFrame, ingestao_ts: str, origem: str) -> pd.DataFrame:
    out = df.copy()
    out["meta_arquivo_origem"] = origem
    out["meta_ingestao_ts"] = ingestao_ts
    return out


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    buf = io.StringIO()
    df.to_csv(buf, index=False, quoting=1, lineterminator="\n")  # 1 = QUOTE_ALL
    return buf.getvalue().encode("utf-8")


def run(settings: Settings, ingestao_ts: str | None = None) -> str:
    ingestao_ts = ingestao_ts or new_ingestao_ts()
    s3 = client("s3", settings)
    legado_key = settings.legado_prefix + LEGADO_FILE_NAME
    origem = f"s3://{settings.bucket}/{legado_key}"

    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / LEGADO_FILE_NAME
        s3.download_file(settings.bucket, legado_key, str(local))
        source_md5 = hashlib.md5(local.read_bytes()).hexdigest()
        frames = extract_sheets(local)

    manifest = {
        "ingestao_ts": ingestao_ts,
        "arquivo_origem": origem,
        "md5_origem": source_md5,
        "git_commit": os.getenv("GITHUB_SHA", "local"),
        "executado_por": os.getenv("GITHUB_ACTOR", os.getenv("USER", "desconhecido")),
        "entidades": {},
    }

    for entidade, df in frames.items():
        prefix = f"{settings.raw_prefix}{entidade}/ingestao_ts={ingestao_ts}/"
        if s3_prefix_has_objects(s3, settings.bucket, prefix):
            raise RuntimeError(f"Carga já existe e a Raw é imutável: {prefix}")
        body = to_csv_bytes(add_audit_columns(df, ingestao_ts, origem))
        s3.put_object(Bucket=settings.bucket, Key=f"{prefix}{entidade}.csv", Body=body)
        manifest["entidades"][entidade] = {"linhas": len(df), "colunas": list(df.columns)}
        log.info("Raw %s: %d linhas -> s3://%s/%s", entidade, len(df), settings.bucket, prefix)

    s3.put_object(
        Bucket=settings.bucket,
        Key=f"{settings.raw_prefix}_controle/ingestao_ts={ingestao_ts}/manifest.json",
        Body=json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
    )
    log.info("Manifesto da carga %s gravado", ingestao_ts)
    return ingestao_ts


if __name__ == "__main__":
    setup_logging()
    print(run(load_settings()))
