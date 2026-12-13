"""Funções de apoio: números, datas, pesquisa e paginação."""
import math
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .erros import ErroRegra


def parse_decimal(texto, campo="valor"):
    """Converte «12,5» ou «12.5» em Decimal, com no máximo 3 casas decimais."""
    bruto = str(texto if texto is not None else "").strip().replace(" ", "").replace(",", ".")
    if not bruto:
        raise ErroRegra(f"Indique o {campo}.")
    try:
        valor = Decimal(bruto)
    except InvalidOperation:
        raise ErroRegra(f"O {campo} «{texto}» não é um número.") from None
    if not valor.is_finite() or abs(valor) >= Decimal("1000000000"):
        raise ErroRegra(f"O {campo} está fora do intervalo permitido.")
    if valor.as_tuple().exponent < -3:
        raise ErroRegra(f"O {campo} só pode ter até 3 casas decimais.")
    return valor


def fmt_num(valor):
    """Mostra um número à portuguesa: vírgula decimal e sem zeros inúteis."""
    if valor is None:
        return ""
    if not isinstance(valor, Decimal):
        valor = Decimal(str(valor))
    texto = f"{valor.normalize():f}"
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def fmt_dt(valor):
    """dd/mm/aaaa HH:MM (24 horas)."""
    if not valor:
        return "—"
    return valor.strftime("%d/%m/%Y %H:%M")


def fmt_data(valor):
    if not valor:
        return "—"
    return valor.strftime("%d/%m/%Y")


def parse_data(texto, fim_do_dia=False):
    """Aceita aaaa-mm-dd (campo de data do navegador) e devolve datetime ou None."""
    texto = (texto or "").strip()
    if not texto:
        return None
    try:
        d = date.fromisoformat(texto)
    except ValueError:
        raise ErroRegra("Data inválida.") from None
    return datetime(d.year, d.month, d.day, 23, 59, 59) if fim_do_dia else datetime(d.year, d.month, d.day)


def parse_data_hora(texto):
    """Aceita aaaa-mm-ddThh:mm (campo datetime-local) e devolve datetime ou None."""
    texto = (texto or "").strip()
    if not texto:
        return None
    try:
        return datetime.fromisoformat(texto)
    except ValueError:
        raise ErroRegra("Data e hora inválidas.") from None


def like(texto):
    """Prepara um texto para LIKE, neutralizando % e _ escritos pelo utilizador."""
    seguro = (texto or "").strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{seguro}%"


def texto_obrigatorio(valor, campo, maximo, minimo=1):
    valor = (valor or "").strip()
    if len(valor) < minimo:
        raise ErroRegra(f"Indique {campo}." if minimo <= 1 else f"{campo.capitalize()}: pelo menos {minimo} caracteres.")
    if len(valor) > maximo:
        raise ErroRegra(f"{campo.capitalize()}: no máximo {maximo} caracteres.")
    return valor


def texto_opcional(valor, campo, maximo):
    valor = (valor or "").strip()
    if len(valor) > maximo:
        raise ErroRegra(f"{campo.capitalize()}: no máximo {maximo} caracteres.")
    return valor or None


def codigo_valido(valor, campo, maximo=20):
    """Códigos: letras, números, ponto, hífen e sublinhado; guardam-se em maiúsculas."""
    valor = texto_obrigatorio(valor, campo, maximo, minimo=2).upper()
    if not re.fullmatch(r"[A-Z0-9._/-]+", valor):
        raise ErroRegra(f"O {campo} só pode ter letras, números, ponto, hífen, barra e sublinhado.")
    return valor


def inteiro_positivo(valor, campo, maximo=10_000_000):
    try:
        n = int(str(valor).strip())
    except (TypeError, ValueError):
        raise ErroRegra(f"A {campo} tem de ser um número inteiro.") from None
    if n < 0 or n > maximo:
        raise ErroRegra(f"A {campo} está fora do intervalo permitido.")
    return n


def paginacao(total, pagina, por_pagina):
    paginas = max(1, math.ceil(total / por_pagina))
    pagina = min(max(1, pagina), paginas)
    return {"total": total, "pagina": pagina, "paginas": paginas, "por_pagina": por_pagina,
            "offset": (pagina - 1) * por_pagina}


def inteiro_ou(valor, por_omissao=1):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return por_omissao
