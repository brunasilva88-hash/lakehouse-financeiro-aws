-- Indicador 1: soma da Curated deve bater com a soma da Trusted
-- (tolerância de meio centavo por linha, por causa do arredondamento).
WITH cur AS (
    SELECT
        SUM(total_pagamento) AS total,
        COUNT(*) AS linhas
    FROM db_financeiro_curated.ind_total_pagamento_fornecedor
),

tru AS (
    SELECT SUM(valor_movimento) AS total
    FROM db_financeiro_trusted.fato_pagamentos
)

SELECT
    cur.total AS curated_total,
    tru.total AS trusted_total,
    ABS(cur.total - tru.total) <= cur.linhas * 0.005 AS ok
FROM cur, tru;
