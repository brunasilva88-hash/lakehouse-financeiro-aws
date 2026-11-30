-- Camada Trusted: fato Recebimentos, particionada por ano/mês do movimento.
CREATE EXTERNAL TABLE IF NOT EXISTS db_financeiro_trusted.fato_recebimentos (
    cod_cliente STRING,
    numero_titulo STRING,
    data_emissao DATE,
    data_vencimento DATE,
    data_movimento DATE,
    valor_movimento DECIMAL(18, 3),
    prazo_dias INT,
    dias_atraso INT,
    dias_antecipado INT,
    flag_em_atraso BOOLEAN,
    flag_em_dia BOOLEAN
)
PARTITIONED BY (
    ano_movimento INT,
    mes_movimento INT
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe'
STORED AS INPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat'
LOCATION 's3://{{ bucket }}/trusted/fato_recebimentos/'
TBLPROPERTIES ('parquet.compression' = 'SNAPPY');
