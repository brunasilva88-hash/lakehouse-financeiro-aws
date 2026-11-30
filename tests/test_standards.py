"""Garante que o próprio repositório respeita os padrões validados no CI."""

import importlib.util

from lakehouse.config import ROOT_DIR

spec = importlib.util.spec_from_file_location(
    "validate_standards", ROOT_DIR / "ci" / "validate_standards.py"
)
vs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vs)


def test_repositorio_respeita_padroes():
    assert vs.main() == 0


def test_detecta_select_estrela(tmp_path):
    f = tmp_path / "01_ind_teste.sql"
    f.write_text("-- teste\nCREATE TABLE db_financeiro_curated.ind_teste AS SELECT * FROM x;")
    vs.ROOT = tmp_path  # relativiza caminhos na mensagem
    errors = vs.check_file("curated", f)
    vs.ROOT = ROOT_DIR
    assert any("SELECT *" in e for e in errors)


def test_detecta_nome_fora_do_padrao(tmp_path):
    f = tmp_path / "IndicadorNovo.sql"
    f.write_text("-- x\nSELECT 1")
    vs.ROOT = tmp_path
    errors = vs.check_file("curated", f)
    vs.ROOT = ROOT_DIR
    assert errors and "nome fora do padrão" in errors[0]
