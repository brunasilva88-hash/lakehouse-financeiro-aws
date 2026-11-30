-- Camada Trusted: dimensão Fornecedor (padronizada, 1 linha por fornecedor).
CREATE EXTERNAL TABLE IF NOT EXISTS db_financeiro_trusted.dim_fornecedor (
    cod_fornecedor STRING,
    razao_social STRING,
    nome_fantasia STRING,
    tipo_fornecedor STRING,
    tipo_pessoa STRING,
    cidade STRING,
    estado STRING,
    sigla_uf STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe'
STORED AS INPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat'
LOCATION 's3://{{ bucket }}/trusted/dim_fornecedor/'
TBLPROPERTIES ('parquet.compression' = 'SNAPPY');
