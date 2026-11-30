-- Indicador 2 - Total de Recebimento por Estado
-- Métrica: total_recebimento (soma de valor_movimento) | Dimensão: estado do cliente
CREATE TABLE db_financeiro_curated.ind_total_recebimento_estado
WITH (
    format = 'PARQUET',
    write_compression = 'SNAPPY',
    external_location = 's3://{{ bucket }}/curated/ind_total_recebimento_estado/'
) AS
SELECT
    *,
    COALESCE(c.estado, 'NAO IDENTIFICADO') AS estado,
    COALESCE(c.sigla_uf, 'ND') AS sigla_uf,
    COUNT(*) AS qtd_recebimentos,
    CAST(SUM(r.valor_movimento) AS DECIMAL(18, 2)) AS total_recebimento,
    CAST(CURRENT_TIMESTAMP AS TIMESTAMP) AS dt_processamento
FROM db_financeiro_trusted.fato_recebimentos AS r
LEFT JOIN db_financeiro_trusted.dim_cliente AS c
    ON r.cod_cliente = c.cod_cliente
GROUP BY
    COALESCE(c.estado, 'NAO IDENTIFICADO'),
    COALESCE(c.sigla_uf, 'ND');
