-- Integridade referencial: títulos sem cadastro na dimensão.
-- Tolerado até 1% (os casos entram como 'NAO IDENTIFICADO' nos indicadores).
WITH pag AS (
    SELECT
        COUNT(*) AS total,
        COUNT_IF(f.cod_fornecedor IS NULL) AS orfaos
    FROM db_financeiro_trusted.fato_pagamentos AS p
    LEFT JOIN db_financeiro_trusted.dim_fornecedor AS f
        ON p.cod_fornecedor = f.cod_fornecedor
),

rec AS (
    SELECT
        COUNT(*) AS total,
        COUNT_IF(c.cod_cliente IS NULL) AS orfaos
    FROM db_financeiro_trusted.fato_recebimentos AS r
    LEFT JOIN db_financeiro_trusted.dim_cliente AS c
        ON r.cod_cliente = c.cod_cliente
)

SELECT
    pag.orfaos AS pagamentos_sem_fornecedor,
    rec.orfaos AS recebimentos_sem_cliente,
    (pag.orfaos <= pag.total * 0.01 AND rec.orfaos <= rec.total * 0.01) AS ok
FROM pag, rec;
