"""Validação de padrões (etapa de CI).

Regras verificadas:
  Nomenclatura
    - sql/raw/       NN_raw_<entidade>.sql
    - sql/trusted/   NN_(dim|fato)_<nome>.sql
    - sql/curated/   NN_ind_<nome>.sql
    - sql/quality/   NN_<nome>.sql
    - tudo em snake_case minúsculo, numeração sem repetição
  Estrutura dos scripts
    - Cada arquivo começa com um comentário explicando o objetivo
    - Uma única instrução por arquivo (Athena executa uma por vez)
    - O nome da tabela criada é igual ao nome do arquivo
    - Raw/Trusted: CREATE EXTERNAL TABLE IF NOT EXISTS no database da camada
    - Curated: CTAS em PARQUET no database curated, gravando em curated/<tabela>/
    - Proibido SELECT * e bucket "chumbado" (usar {{ bucket }})
    - Quality: a consulta precisa devolver a coluna "ok"

Saída != 0 se houver qualquer violação (o pipeline de CI falha).
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"

PATTERNS = {
    "raw": re.compile(r"^\d{2}_raw_[a-z0-9_]+\.sql$"),
    "trusted": re.compile(r"^\d{2}_(dim|fato)_[a-z0-9_]+\.sql$"),
    "curated": re.compile(r"^\d{2}_ind_[a-z0-9_]+\.sql$"),
    "quality": re.compile(r"^\d{2}_[a-z0-9_]+\.sql$"),
}
DATABASE = {
    "raw": "db_financeiro_raw",
    "trusted": "db_financeiro_trusted",
    "curated": "db_financeiro_curated",
}


def strip_comments(sql: str) -> str:
    return re.sub(r"--[^\n]*", "", sql)


def check_file(layer: str, path: Path) -> list[str]:
    errors: list[str] = []
    name = path.name
    rel = path.relative_to(ROOT)
    if not PATTERNS[layer].match(name):
        errors.append(f"{rel}: nome fora do padrão {PATTERNS[layer].pattern}")
        return errors

    text = path.read_text(encoding="utf-8")
    body = strip_comments(text)
    upper = body.upper()
    table = path.stem.split("_", 1)[1]

    if not text.lstrip().startswith("--"):
        errors.append(f"{rel}: comece o arquivo com um comentário descrevendo o objetivo")
    if body.strip().rstrip(";").count(";") > 0:
        errors.append(f"{rel}: apenas uma instrução SQL por arquivo")
    if re.search(r"SELECT\s+\*", upper) or re.search(r"\.\*", body):
        errors.append(f"{rel}: SELECT * não é permitido; liste as colunas")
    if re.search(r"s3://(?!\{\{ bucket \}\})", body):
        errors.append(f"{rel}: use s3://{{{{ bucket }}}}/... em vez do nome do bucket")

    if layer in ("raw", "trusted"):
        expected = f"CREATE EXTERNAL TABLE IF NOT EXISTS {DATABASE[layer]}.{table}".upper()
        if expected not in " ".join(upper.split()):
            errors.append(f"{rel}: esperado '{expected.lower()} (...)'")
        if f"/{layer}/{table}/".upper() not in upper and layer == "trusted":
            errors.append(f"{rel}: LOCATION deve ser s3://{{{{ bucket }}}}/trusted/{table}/")
    elif layer == "curated":
        expected = f"CREATE TABLE {DATABASE['curated']}.{table}".upper()
        if expected not in " ".join(upper.split()):
            errors.append(f"{rel}: esperado '{expected.lower()}' (CTAS)")
        if "FORMAT = 'PARQUET'" not in " ".join(upper.split()):
            errors.append(f"{rel}: CTAS deve usar format = 'PARQUET'")
        if f"/curated/{table}/" not in body:
            errors.append(f"{rel}: external_location deve ser .../curated/{table}/")
    elif layer == "quality":
        if not re.search(r"\bAS\s+OK\b", upper):
            errors.append(f"{rel}: a checagem deve retornar uma coluna 'ok' (boolean)")
    return errors


def main() -> int:
    errors: list[str] = []
    for layer in PATTERNS:
        files = sorted((SQL / layer).glob("*"))
        if not files:
            errors.append(f"sql/{layer}/: nenhum script encontrado")
        numbers = [f.name[:2] for f in files]
        dup = {n for n in numbers if numbers.count(n) > 1}
        if dup:
            errors.append(f"sql/{layer}/: numeração repetida {sorted(dup)}")
        for f in files:
            errors.extend(check_file(layer, f))

    curated = list((SQL / "curated").glob("*.sql"))
    if len(curated) < 4:
        errors.append("sql/curated/: o projeto exige os 4 indicadores")

    for py in list((ROOT / "src").rglob("*.py")) + list((ROOT / "glue").rglob("*.py")):
        if not re.match(r"^[a-z0-9_]+\.py$", py.name):
            errors.append(f"{py.relative_to(ROOT)}: arquivos Python em snake_case")

    if errors:
        print("Violações de padrão encontradas:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("Padrões OK: nomenclatura e estrutura dos scripts validadas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
