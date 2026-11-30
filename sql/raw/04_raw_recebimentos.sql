-- Camada Raw: aba 'recebimentos' da planilha, exatamente como na origem (tudo texto).
-- Cada carga fica em uma partição ingestao_ts (histórico completo e imutável).
CREATE EXTERNAL TABLE IF NOT EXISTS db_financeiro_raw.raw_recebimentos (
    codigocliente STRING,
    numerotitulo STRING,
    dataemissao STRING,
    datavencimento STRING,
    datamovimento STRING,
    valormovimento STRING,
    prazorecebimento STRING,
    diasatraso STRING,
    diasantecipado STRING,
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
LOCATION 's3://{{ bucket }}/raw/recebimentos/'
TBLPROPERTIES ('skip.header.line.count' = '1');
