"""Testes unitários das funções de apoio (números, datas, texto, exportação). Não precisam de base de dados."""
from datetime import datetime
from decimal import Decimal

import pytest

from gesrec import util
from gesrec.erros import ErroRegra
from gesrec.servicos import exportacao


@pytest.mark.parametrize("texto, esperado", [
    ("12,5", Decimal("12.5")), ("12.5", Decimal("12.5")), (" 1 000 ", Decimal("1000")),
    ("-3,25", Decimal("-3.25")), ("0", Decimal("0")),
])
def test_parse_decimal_aceita_virgula_e_ponto(texto, esperado):
    assert util.parse_decimal(texto) == esperado


@pytest.mark.parametrize("texto", ["", "abc", "1,2,3", "1,2345", "NaN", "Infinity", "1e30", "999999999999"])
def test_parse_decimal_recusa_valores_invalidos(texto):
    with pytest.raises(ErroRegra):
        util.parse_decimal(texto)


def test_fmt_num_usa_virgula_e_tira_zeros_inuteis():
    assert util.fmt_num(Decimal("470.000")) == "470"
    assert util.fmt_num(Decimal("12.500")) == "12,5"
    assert util.fmt_num(Decimal("0.250")) == "0,25"
    assert util.fmt_num(None) == ""
    assert util.fmt_num(Decimal("1000")) == "1000"


def test_formatos_de_data():
    d = datetime(2026, 12, 5, 8, 7)
    assert util.fmt_dt(d) == "05/12/2026 08:07"
    assert util.fmt_data(d) == "05/12/2026"
    assert util.fmt_dt(None) == "—"


def test_parse_data():
    assert util.parse_data("2026-12-05") == datetime(2026, 12, 5)
    assert util.parse_data("2026-12-05", fim_do_dia=True) == datetime(2026, 12, 5, 23, 59, 59)
    assert util.parse_data("") is None
    with pytest.raises(ErroRegra):
        util.parse_data("05/12/2026")


def test_like_neutraliza_curingas():
    assert util.like("100%") == "%100\\%%"
    assert util.like("a_b") == "%a\\_b%"
    assert util.like("a\\b") == "%a\\\\b%"


def test_codigo_valido():
    assert util.codigo_valido("inj-03", "código") == "INJ-03"
    for mau in ("", "A", "INJ 03", "INJ;03", "x" * 30, "<b>"):
        with pytest.raises(ErroRegra):
            util.codigo_valido(mau, "código", 20)


def test_paginacao():
    p = util.paginacao(31, 2, 15)
    assert (p["paginas"], p["pagina"], p["offset"]) == (3, 2, 15)
    assert util.paginacao(0, 5, 15)["pagina"] == 1
    assert util.paginacao(31, 99, 15)["pagina"] == 3


def test_csv_tem_bom_ponto_e_virgula_e_virgula_decimal():
    dados = exportacao.csv_bytes(["a", "b"], [("x", Decimal("12.500"))])
    assert dados.startswith(b"\xef\xbb\xbf")
    assert dados.decode("utf-8-sig").splitlines() == ["a;b", "x;12,5"]


@pytest.mark.parametrize("texto", ["=1+1", "+SUM(A1)", "-2+3", "@cmd", "\tx"])
def test_csv_neutraliza_formulas(texto):
    celula = exportacao.csv_bytes(["c"], [(texto,)]).decode("utf-8-sig").splitlines()[1]
    assert celula.startswith("'")


def test_csv_nao_estraga_numeros_negativos():
    assert exportacao.csv_bytes(["c"], [(Decimal("-5.5"),)]).decode("utf-8-sig").splitlines()[1] == "-5,5"
