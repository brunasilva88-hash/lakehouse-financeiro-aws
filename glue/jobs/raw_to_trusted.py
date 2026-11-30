"""AWS Glue Job (Spark) - Raw -> Trusted.

Parâmetros do job:
    --BUCKET        nome do bucket do Lakehouse
    --INGESTAO_TS   timestamp da carga Raw a processar (ex.: 20261129T163000Z)

O que este job faz:
    1. Lê os CSVs brutos da carga informada
    2. Padroniza nomes de colunas (snake_case) e textos (trim/maiúsculas)
    3. Converte tipos (datas, decimais, inteiros)
    4. Separa fatos e dimensões e deriva a dimensão Localidade
    5. Cria flags analíticas (em dia / em atraso)
    6. Grava em Parquet; fatos particionados por ano e mês do movimento

As funções de transformação usam apenas PySpark, então podem ser testadas
fora do Glue (ver tests/test_glue_transform.py).
"""

import sys

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: N812 (convenção PySpark)

# ---------------------------------------------------------------- mapeamentos
RENAME = {
    "cliente": {
        "CodigoCliente": "cod_cliente",
        "RazaoSocial": "razao_social",
        "NomeFantasia": "nome_fantasia",
        "TipoPessoa": "tipo_pessoa",
        "TipoCliente": "tipo_cliente",
        "Municipio": "cidade",
        "UF": "estado",
        "Segmento": "segmento",
    },
    "fornecedor": {
        "CodigoFornecedor": "cod_fornecedor",
        "RazaoSocial": "razao_social",
        "NomeFantasia": "nome_fantasia",
        "TipoFornecedor": "tipo_fornecedor",
        "TipoPessoa": "tipo_pessoa",
        "Municipio": "cidade",
        "UF": "estado",
    },
    "pagamentos": {
        "CodigoFornecedor": "cod_fornecedor",
        "NumeroTitulo": "numero_titulo",
        "DataEmissao": "data_emissao",
        "DataVencimento": "data_vencimento",
        "DataMovimento": "data_movimento",
        "ValorMovimento": "valor_movimento",
        "PrazoPagamento": "prazo_dias",
        "DiasAtraso": "dias_atraso",
        "DiasAntecipado": "dias_antecipado",
    },
    "recebimentos": {
        "CodigoCliente": "cod_cliente",
        "NumeroTitulo": "numero_titulo",
        "DataEmissao": "data_emissao",
        "DataVencimento": "data_vencimento",
        "DataMovimento": "data_movimento",
        "ValorMovimento": "valor_movimento",
        "PrazoRecebimento": "prazo_dias",
        "DiasAtraso": "dias_atraso",
        "DiasAntecipado": "dias_antecipado",
    },
}

SIGLA_UF = {
    "ACRE": "AC",
    "ALAGOAS": "AL",
    "AMAPÁ": "AP",
    "AMAZONAS": "AM",
    "BAHIA": "BA",
    "CEARÁ": "CE",
    "DISTRITO FEDERAL": "DF",
    "ESPÍRITO SANTO": "ES",
    "GOIÁS": "GO",
    "MARANHÃO": "MA",
    "MATO GROSSO": "MT",
    "MATO GROSSO DO SUL": "MS",
    "MINAS GERAIS": "MG",
    "PARÁ": "PA",
    "PARAÍBA": "PB",
    "PARANÁ": "PR",
    "PERNAMBUCO": "PE",
    "PIAUÍ": "PI",
    "RIO DE JANEIRO": "RJ",
    "RIO GRANDE DO NORTE": "RN",
    "RIO GRANDE DO SUL": "RS",
    "RONDÔNIA": "RO",
    "RORAIMA": "RR",
    "SANTA CATARINA": "SC",
    "SÃO PAULO": "SP",
    "SERGIPE": "SE",
    "TOCANTINS": "TO",
}


# ---------------------------------------------------------- transformações
def clean_text(col: str):
    """Remove espaços extras; texto vazio vira NULL."""
    trimmed = F.regexp_replace(F.trim(F.col(col)), r"\s+", " ")
    return F.when(trimmed == "", None).otherwise(trimmed)


def clean_key(col: str):
    """Chaves vêm como texto ou número na origem; padroniza como texto maiúsculo."""
    return F.upper(F.regexp_replace(clean_text(col), r"\.0$", ""))


def rename_columns(df: DataFrame, entidade: str) -> DataFrame:
    mapping = RENAME[entidade]
    missing = set(mapping) - set(df.columns)
    if missing:
        raise ValueError(f"[{entidade}] colunas ausentes na Raw: {sorted(missing)}")
    return df.select(*[F.col(src).alias(dst) for src, dst in mapping.items()])


def add_sigla_uf(df: DataFrame) -> DataFrame:
    pairs = [F.lit(x) for kv in SIGLA_UF.items() for x in kv]
    return df.withColumn("sigla_uf", F.create_map(*pairs)[F.col("estado")])


def transform_dimensao(df_raw: DataFrame, entidade: str) -> DataFrame:
    key = "cod_cliente" if entidade == "cliente" else "cod_fornecedor"
    df = rename_columns(df_raw, entidade)
    for c in df.columns:
        df = df.withColumn(c, clean_key(c) if c == key else clean_text(c))
    df = df.withColumn("cidade", F.upper("cidade")).withColumn("estado", F.upper("estado"))
    df = add_sigla_uf(df)
    return df.dropDuplicates([key])


def transform_localidade(dim_cliente: DataFrame, dim_fornecedor: DataFrame) -> DataFrame:
    """Dimensão Localidade (Estado/Cidade) derivada das duas dimensões."""
    cols = ["estado", "sigla_uf", "cidade"]
    loc = dim_cliente.select(*cols).unionByName(dim_fornecedor.select(*cols)).distinct()
    return loc.withColumn("id_localidade", F.xxhash64("estado", "cidade")).select(
        "id_localidade", *cols
    )


def transform_fato(df_raw: DataFrame, entidade: str) -> DataFrame:
    key = "cod_cliente" if entidade == "recebimentos" else "cod_fornecedor"
    df = rename_columns(df_raw, entidade)
    df = (
        df.withColumn(key, clean_key(key))
        .withColumn("numero_titulo", clean_key("numero_titulo"))
        .withColumn("data_emissao", F.to_date(F.substring("data_emissao", 1, 10)))
        .withColumn("data_vencimento", F.to_date(F.substring("data_vencimento", 1, 10)))
        .withColumn("data_movimento", F.to_date(F.substring("data_movimento", 1, 10)))
        .withColumn("valor_movimento", F.col("valor_movimento").cast("decimal(18,3)"))
        .withColumn("prazo_dias", F.col("prazo_dias").cast("int"))
        .withColumn("dias_atraso", F.col("dias_atraso").cast("int"))
        .withColumn("dias_antecipado", F.col("dias_antecipado").cast("int"))
    )
    return (
        df.withColumn("flag_em_atraso", F.col("dias_atraso") > 0)
        .withColumn("flag_em_dia", F.col("dias_atraso") == 0)
        .withColumn("ano_movimento", F.year("data_movimento"))
        .withColumn("mes_movimento", F.month("data_movimento"))
    )


def quality_report(df: DataFrame, nome: str, key: str) -> dict:
    """Métricas simples de qualidade, registradas no log do job (CloudWatch)."""
    total = df.count()
    nulos_chave = df.filter(F.col(key).isNull()).count()
    rep = {"tabela": nome, "linhas": total, "chave_nula": nulos_chave}
    if "data_movimento" in df.columns:
        rep["data_invalida"] = df.filter(F.col("data_movimento").isNull()).count()
        rep["valor_nulo"] = df.filter(F.col("valor_movimento").isNull()).count()
    if total == 0 or nulos_chave > 0 or rep.get("data_invalida", 0) > 0:
        raise ValueError(f"Falha de qualidade em {nome}: {rep}")
    return rep


def read_raw(spark: SparkSession, bucket: str, entidade: str, ts: str) -> DataFrame:
    path = f"s3://{bucket}/raw/{entidade}/ingestao_ts={ts}/"
    return (
        spark.read.option("header", True)
        .option("quote", '"')
        .option("escape", '"')
        .option("encoding", "UTF-8")
        .csv(path)
    )


def build_trusted(raw: dict[str, DataFrame]) -> dict[str, tuple[DataFrame, list[str]]]:
    """Recebe os DataFrames brutos e devolve {tabela: (df, colunas_de_particao)}."""
    dim_cliente = transform_dimensao(raw["cliente"], "cliente")
    dim_fornecedor = transform_dimensao(raw["fornecedor"], "fornecedor")
    part = ["ano_movimento", "mes_movimento"]
    return {
        "dim_cliente": (dim_cliente, []),
        "dim_fornecedor": (dim_fornecedor, []),
        "dim_localidade": (transform_localidade(dim_cliente, dim_fornecedor), []),
        "fato_pagamentos": (transform_fato(raw["pagamentos"], "pagamentos"), part),
        "fato_recebimentos": (transform_fato(raw["recebimentos"], "recebimentos"), part),
    }


KEYS = {
    "dim_cliente": "cod_cliente",
    "dim_fornecedor": "cod_fornecedor",
    "dim_localidade": "id_localidade",
    "fato_pagamentos": "cod_fornecedor",
    "fato_recebimentos": "cod_cliente",
}


def write_trusted(df: DataFrame, path: str, partitions: list[str]) -> None:
    """Trusted reflete a carga mais recente (full load); histórico fica na Raw."""
    if partitions:
        df = df.repartition(*partitions)
    writer = df.write.mode("overwrite").option("compression", "snappy")
    if partitions:
        writer = writer.partitionBy(*partitions)
    writer.parquet(path)


def main() -> None:
    from awsglue.context import GlueContext  # disponíveis apenas dentro do Glue
    from awsglue.job import Job
    from awsglue.utils import getResolvedOptions
    from pyspark.context import SparkContext

    args = getResolvedOptions(sys.argv, ["JOB_NAME", "BUCKET", "INGESTAO_TS"])
    glue_ctx = GlueContext(SparkContext.getOrCreate())
    spark = glue_ctx.spark_session
    job = Job(glue_ctx)
    job.init(args["JOB_NAME"], args)
    logger = glue_ctx.get_logger()

    bucket, ts = args["BUCKET"], args["INGESTAO_TS"]
    raw = {e: read_raw(spark, bucket, e, ts) for e in RENAME}
    for tabela, (df, parts) in build_trusted(raw).items():
        df = df.cache()
        logger.info(f"QUALIDADE {quality_report(df, tabela, KEYS[tabela])}")
        write_trusted(df, f"s3://{bucket}/trusted/{tabela}/", parts)
        logger.info(f"Trusted {tabela} gravada (carga {ts})")
        df.unpersist()
    job.commit()


if __name__ == "__main__":
    main()
