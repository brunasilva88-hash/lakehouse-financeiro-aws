-- Camada Trusted: dimensão Localidade (Estado/Cidade), derivada de Cliente e Fornecedor.
CREATE EXTERNAL TABLE IF NOT EXISTS db_financeiro_trusted.dim_localidade (
    id_localidade BIGINT,
    estado STRING,
    sigla_uf STRING,
    cidade STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe'
STORED AS INPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat'
LOCATION 's3://{{ bucket }}/trusted/dim_localidade/'
TBLPROPERTIES ('parquet.compression' = 'SNAPPY');
