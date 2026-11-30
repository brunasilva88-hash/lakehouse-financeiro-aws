-- Indicador 4: quantidade em atraso na Curated = quantidade na Trusted.
WITH cur AS (
    SELECT SUM(qtd_pagamentos_em_atraso) AS qtd
    FROM db_financeiro_curated.ind_qtd_pagamento_atraso_estado
),

tru AS (
    SELECT COUNT(*) AS qtd
    FROM db_financeiro_trusted.fato_pagamentos
    WHERE dias_atraso > 0
)

SELECT
    cur.qtd AS curated_qtd,
    tru.qtd AS trusted_qtd,
    cur.qtd = tru.qtd AS ok
FROM cur, tru;
