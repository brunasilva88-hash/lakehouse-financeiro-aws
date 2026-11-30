"""Testes das transformações do Glue Job com PySpark local.

Usa a planilha real: extrai como a Raw faz e aplica as funções do job.
Pulado automaticamente se o PySpark não estiver instalado.
"""

import importlib.util

import pytest

from lakehouse.config import ROOT_DIR
from lakehouse.ingest_raw import extract_sheets

pyspark = pytest.importorskip("pyspark")

spec = importlib.util.spec_from_file_location(
    "raw_to_trusted", ROOT_DIR / "glue" / "jobs" / "raw_to_trusted.py"
)
job = importlib.util.module_from_spec(spec)
spec.loader.exec_module(job)


@pytest.fixture(scope="module")
def trusted():
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.master("local[2]")
        .appName("tests")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    frames = extract_sheets(ROOT_DIR / "data" / "legado" / "Base_Financeiro.xlsx")
    # Lista de linhas (e não DataFrame pandas): compatível com PySpark 3.3 + pandas 2
    raw = {
        k: spark.createDataFrame(v.fillna("").astype(str).values.tolist(), list(v.columns))
        for k, v in frames.items()
    }
    yield {k: df for k, (df, _) in job.build_trusted(raw).items()}, frames
    spark.stop()


def test_tabelas_geradas(trusted):
    tables, _ = trusted
    assert set(tables) == {
        "dim_cliente",
        "dim_fornecedor",
        "dim_localidade",
        "fato_pagamentos",
        "fato_recebimentos",
    }


def test_contagem_fatos_igual_raw(trusted):
    tables, frames = trusted
    assert tables["fato_pagamentos"].count() == len(frames["pagamentos"])
    assert tables["fato_recebimentos"].count() == len(frames["recebimentos"])


def test_tipos_convertidos(trusted):
    tables, _ = trusted
    types = dict(tables["fato_pagamentos"].dtypes)
    assert types["data_movimento"] == "date"
    assert types["valor_movimento"] == "decimal(18,3)"
    assert types["dias_atraso"] == "int"
    assert types["flag_em_atraso"] == "boolean"


def test_qualidade_sem_chave_nula(trusted):
    tables, _ = trusted
    for name, df in tables.items():
        rep = job.quality_report(df, name, job.KEYS[name])
        assert rep["chave_nula"] == 0


def test_sigla_uf_preenchida(trusted):
    tables, _ = trusted
    assert tables["dim_cliente"].filter("sigla_uf IS NULL").count() == 0


def test_flags_mutuamente_exclusivas(trusted):
    tables, _ = trusted
    df = tables["fato_recebimentos"]
    assert df.filter("flag_em_dia = flag_em_atraso").count() == 0
