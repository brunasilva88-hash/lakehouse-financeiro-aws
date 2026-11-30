-- Camada Raw: aba 'cliente' da planilha, exatamente como na origem (tudo texto).
-- Cada carga fica em uma partição ingestao_ts (histórico completo e imutável).
CREATE EXTERNAL TABLE IF NOT EXISTS db_financeiro_raw.raw_cliente (
    codigocliente STRING,
    razaosocial STRING,
    nomefantasia STRING,
    tipopessoa STRING,
    tipocliente STRING,
    municipio STRING,
    uf STRING,
    segmento STRING,
    meta_arquivo_origem STRING,
    meta_ingestao_ts STRING
)
PARTITIONED BY (ingestao_ts STRING)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    'separatorChar' = ',',
    'quoteChar' = '"'
)
STORED AS TEXTFILE
LOCATION 's3://{{ bucket }}/raw/cliente/'
TBLPROPERTIES ('skip.header.line.count' = '1');
