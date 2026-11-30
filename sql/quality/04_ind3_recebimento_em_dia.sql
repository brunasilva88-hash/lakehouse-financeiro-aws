-- Indicador 3: quantidade em dia na Curated = quantidade na Trusted.
WITH cur AS (
    SELECT SUM(qtd_recebimentos_em_dia) AS qtd
    FROM db_financeiro_curated.ind_qtd_recebimento_em_dia_cidade
),

tru AS (
    SELECT COUNT(*) AS qtd
    FROM db_financeiro_trusted.fato_recebimentos
    WHERE dias_atraso = 0
)

SELECT
    cur.qtd AS curated_qtd,
    tru.qtd AS trusted_qtd,
    cur.qtd = tru.qtd AS ok
FROM cur, tru;
