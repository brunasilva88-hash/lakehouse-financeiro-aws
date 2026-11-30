-- Camada Trusted: dimensão Cliente (padronizada, 1 linha por cliente).
CREATE EXTERNAL TABLE IF NOT EXISTS db_financeiro_trusted.dim_cliente (
    cod_cliente STRING,
    razao_social STRING,
    nome_fantasia STRING,
    tipo_pessoa STRING,
    tipo_cliente STRING,
    cidade STRING,
    estado STRING,
    segmento STRING,
    sigla_uf STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe'
STORED AS INPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat'
LOCATION 's3://{{ bucket }}/trusted/dim_cliente/'
TBLPROPERTIES ('parquet.compression' = 'SNAPPY');
