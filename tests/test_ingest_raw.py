"""Testes da ingestão Legado -> Raw (sem AWS: usa a planilha do repositório)."""

import csv
import io

import pytest

from lakehouse.config import ROOT_DIR, SHEETS
from lakehouse.ingest_raw import add_audit_columns, extract_sheets, new_ingestao_ts, to_csv_bytes

XLSX = ROOT_DIR / "data" / "legado" / "Base_Financeiro.xlsx"


@pytest.fixture(scope="module")
def frames():
    return extract_sheets(XLSX)


def test_todas_as_abas_extraidas(frames):
    assert set(frames) == set(SHEETS.values())
    assert all(len(df) > 0 for df in frames.values())


def test_raw_mantem_tudo_como_texto(frames):
    for df in frames.values():
        assert all(str(t) in ("object", "str", "string") for t in df.dtypes)


def test_chaves_numericas_nao_viram_float(frames):
    # Raw não pode gravar "101.0" no lugar de "101"
    assert not frames["cliente"]["CodigoCliente"].str.endswith(".0").any()


def test_colunas_de_auditoria(frames):
    out = add_audit_columns(frames["pagamentos"].head(3), "20260101T000000Z", "s3://b/x")
    assert out["meta_ingestao_ts"].unique().tolist() == ["20260101T000000Z"]
    assert out["meta_arquivo_origem"].unique().tolist() == ["s3://b/x"]


def test_csv_preserva_virgulas_e_acentos(frames):
    df = frames["fornecedor"].head(50)
    data = to_csv_bytes(df).decode("utf-8")
    rows = list(csv.reader(io.StringIO(data)))
    assert rows[0] == list(df.columns)
    assert len(rows) == len(df) + 1


def test_formato_timestamp():
    ts = new_ingestao_ts()
    assert len(ts) == 16 and ts.endswith("Z") and "T" in ts


def test_render_sql_substitui_bucket_e_remove_comentarios():
    from lakehouse.aws import render_sql
    from lakehouse.config import Settings

    cfg = Settings(bucket="meu-bucket", region="us-east-1", glue_role_arn="", athena_workgroup="p")
    f = ROOT_DIR / "sql" / "curated" / "01_ind_total_pagamento_fornecedor.sql"
    sql = render_sql(f, cfg)
    assert "s3://meu-bucket/curated/ind_total_pagamento_fornecedor/" in sql
    assert "--" not in sql and not sql.endswith(";")
