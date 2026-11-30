-- Reconciliação Raw x Trusted: a última carga Raw deve ter o mesmo número
-- de linhas que as tabelas fato na Trusted.
WITH raw_pag AS (
    SELECT COUNT(*) AS qtd
    FROM db_financeiro_raw.raw_pagamentos AS r
    WHERE r.ingestao_ts = (
        SELECT MAX(u.ingestao_ts) FROM db_financeiro_raw.raw_pagamentos AS u
    )
),

raw_rec AS (
    SELECT COUNT(*) AS qtd
    FROM db_financeiro_raw.raw_recebimentos AS r
    WHERE r.ingestao_ts = (
        SELECT MAX(u.ingestao_ts) FROM db_financeiro_raw.raw_recebimentos AS u
    )
),

tru_pag AS (
    SELECT COUNT(*) AS qtd FROM db_financeiro_trusted.fato_pagamentos
),

tru_rec AS (
    SELECT COUNT(*) AS qtd FROM db_financeiro_trusted.fato_recebimentos
)

SELECT
    raw_pag.qtd AS raw_pagamentos,
    tru_pag.qtd AS trusted_pagamentos,
    raw_rec.qtd AS raw_recebimentos,
    tru_rec.qtd AS trusted_recebimentos,
    (raw_pag.qtd = tru_pag.qtd AND raw_rec.qtd = tru_rec.qtd) AS ok
FROM raw_pag, tru_pag, raw_rec, tru_rec;
