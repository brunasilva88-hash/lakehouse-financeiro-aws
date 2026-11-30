-- Indicador 2: soma da Curated deve bater com a soma da Trusted.
WITH cur AS (
    SELECT
        SUM(total_recebimento) AS total,
        COUNT(*) AS linhas
    FROM db_financeiro_curated.ind_total_recebimento_estado
),

tru AS (
    SELECT SUM(valor_movimento) AS total
    FROM db_financeiro_trusted.fato_recebimentos
)

SELECT
    cur.total AS curated_total,
    tru.total AS trusted_total,
    ABS(cur.total - tru.total) <= cur.linhas * 0.005 AS ok
FROM cur, tru;
