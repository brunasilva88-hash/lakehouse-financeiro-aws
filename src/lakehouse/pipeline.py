"""Pipeline completo (o mesmo que o CD executa), em ordem:

    0. bootstrap   - bucket, camadas e databases
    1. legado      - Excel original -> legado/
    2. raw         - Legado -> Raw (CSV por aba, versionado por timestamp)
    3. glue        - Raw -> Trusted (Parquet particionado)
    4. catalog     - tabelas no Glue Data Catalog + partições
    5. curated     - CTAS Trusted -> Curated (4 indicadores)
    6. quality     - reconciliação Trusted x Curated

Uso:
    python -m lakehouse.pipeline                 # tudo
    python -m lakehouse.pipeline --from curated  # recomeça de uma etapa
"""

import argparse
import logging

from lakehouse import bootstrap, ingest_legado, ingest_raw, run_glue, run_sql
from lakehouse.aws import setup_logging
from lakehouse.config import load_settings

log = logging.getLogger("lakehouse.pipeline")

ORDER = ["bootstrap", "legado", "raw", "glue", "catalog", "curated", "quality"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--from", dest="start", choices=ORDER, default="bootstrap")
    parser.add_argument("--ingestao-ts", help="carga Raw existente (para --from glue)")
    args = parser.parse_args()

    setup_logging()
    cfg = load_settings()
    ts = args.ingestao_ts
    steps = ORDER[ORDER.index(args.start) :]
    if "glue" in steps and "raw" not in steps and not ts:
        raise SystemExit("Informe --ingestao-ts ao recomeçar a partir da etapa glue")

    for step in steps:
        log.info("===== ETAPA %s =====", step.upper())
        if step == "bootstrap":
            bootstrap.run(cfg)
        elif step == "legado":
            ingest_legado.run(cfg)
        elif step == "raw":
            ts = ingest_raw.run(cfg)
        elif step == "glue":
            run_glue.deploy_job(cfg)
            run_glue.run_job(cfg, ts)
        elif step == "catalog":
            run_sql.run_catalog(cfg)
        elif step == "curated":
            run_sql.run_curated(cfg)
        elif step == "quality":
            run_sql.run_quality(cfg)
    log.info("Pipeline finalizado com sucesso (carga %s)", ts)


if __name__ == "__main__":
    main()
