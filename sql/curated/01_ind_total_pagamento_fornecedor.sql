-- Indicador 1 - Total de Pagamento por Fornecedor
-- Métrica: total_pagamento (soma de valor_movimento) | Dimensão: fornecedor
-- Pagamentos sem fornecedor cadastrado entram como 'NAO IDENTIFICADO'.
CREATE TABLE db_financeiro_curated.ind_total_pagamento_fornecedor
WITH (
    format = 'PARQUET',
    write_compression = 'SNAPPY',
    external_location = 's3://{{ bucket }}/curated/ind_total_pagamento_fornecedor/'
) AS
SELECT
    p.cod_fornecedor,
    COALESCE(f.razao_social, 'NAO IDENTIFICADO') AS fornecedor,
    COALESCE(f.estado, 'NAO IDENTIFICADO') AS estado,
    COUNT(*) AS qtd_pagamentos,
    CAST(SUM(p.valor_movimento) AS DECIMAL(18, 2)) AS total_pagamento,
    CAST(CURRENT_TIMESTAMP AS TIMESTAMP) AS dt_processamento
FROM db_financeiro_trusted.fato_pagamentos AS p
LEFT JOIN db_financeiro_trusted.dim_fornecedor AS f
    ON p.cod_fornecedor = f.cod_fornecedor
GROUP BY
    p.cod_fornecedor,
    COALESCE(f.razao_social, 'NAO IDENTIFICADO'),
    COALESCE(f.estado, 'NAO IDENTIFICADO');
