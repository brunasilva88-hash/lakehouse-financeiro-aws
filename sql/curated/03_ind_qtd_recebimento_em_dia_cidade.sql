-- Indicador 3 - Quantidade de Recebimentos em Dia por Cidade
-- Regra: "em dia" = recebido até a data de vencimento (dias_atraso = 0).
-- Métrica: qtd_recebimentos_em_dia | Dimensão: cidade do cliente (com estado)
CREATE TABLE db_financeiro_curated.ind_qtd_recebimento_em_dia_cidade
WITH (
    format = 'PARQUET',
    write_compression = 'SNAPPY',
    external_location = 's3://{{ bucket }}/curated/ind_qtd_recebimento_em_dia_cidade/'
) AS
SELECT
    COALESCE(c.cidade, 'NAO IDENTIFICADO') AS cidade,
    COALESCE(c.estado, 'NAO IDENTIFICADO') AS estado,
    COUNT(*) AS qtd_recebimentos_em_dia,
    CAST(CURRENT_TIMESTAMP AS TIMESTAMP) AS dt_processamento
FROM db_financeiro_trusted.fato_recebimentos AS r
LEFT JOIN db_financeiro_trusted.dim_cliente AS c
    ON r.cod_cliente = c.cod_cliente
WHERE r.flag_em_dia
GROUP BY
    COALESCE(c.cidade, 'NAO IDENTIFICADO'),
    COALESCE(c.estado, 'NAO IDENTIFICADO');
