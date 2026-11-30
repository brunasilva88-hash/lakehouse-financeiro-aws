-- Indicador 4 - Quantidade de Pagamentos em Atraso por Estado
-- Regra: "em atraso" = pago depois da data de vencimento (dias_atraso > 0).
-- Métrica: qtd_pagamentos_em_atraso | Dimensão: estado do fornecedor
CREATE TABLE db_financeiro_curated.ind_qtd_pagamento_atraso_estado
WITH (
    format = 'PARQUET',
    write_compression = 'SNAPPY',
    external_location = 's3://{{ bucket }}/curated/ind_qtd_pagamento_atraso_estado/'
) AS
SELECT
    COALESCE(f.estado, 'NAO IDENTIFICADO') AS estado,
    COALESCE(f.sigla_uf, 'ND') AS sigla_uf,
    COUNT(*) AS qtd_pagamentos_em_atraso,
    CAST(CURRENT_TIMESTAMP AS TIMESTAMP) AS dt_processamento
FROM db_financeiro_trusted.fato_pagamentos AS p
LEFT JOIN db_financeiro_trusted.dim_fornecedor AS f
    ON p.cod_fornecedor = f.cod_fornecedor
WHERE p.flag_em_atraso
GROUP BY
    COALESCE(f.estado, 'NAO IDENTIFICADO'),
    COALESCE(f.sigla_uf, 'ND');
