"""Ajudantes para escrever ficheiros .dot (Graphviz): classes UML e tabelas do modelo de dados."""

FONTE = "Carlito"
AZUL = "#1f3f8f"
TINTA = "#1d2a35"
SUAVE = "#5b6a77"


def esc(texto):
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _bloco(linhas, tam=None):
    """Várias linhas alinhadas à esquerda dentro de uma célula HTML."""
    if not linhas:
        return " "
    return "".join(f'{esc(l)}<BR ALIGN="LEFT"/>' for l in linhas)


def classe(nome, atributos, operacoes=(), estereotipo=None, fundo="#e6edfa", enumeracao=False):
    """Caixa UML com três compartimentos (nome, atributos, operações)."""
    cab = f"<B>{esc(nome)}</B>"
    if estereotipo:
        cab = f'<FONT POINT-SIZE="10" COLOR="{SUAVE}">«{esc(estereotipo)}»</FONT><BR/>' + cab
    partes = [f'<TR><TD BGCOLOR="{fundo}" CELLPADDING="5">{cab}</TD></TR>',
              f'<TR><TD PORT="attrs" ALIGN="LEFT" BALIGN="LEFT" CELLPADDING="5">{_bloco(atributos)}</TD></TR>']
    if operacoes:
        partes.append(f'<TR><TD PORT="ops" ALIGN="LEFT" BALIGN="LEFT" CELLPADDING="5">{_bloco(operacoes)}</TD></TR>')
    return ('<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" COLOR="' + AZUL + '" BGCOLOR="white">'
            + "".join(partes) + "</TABLE>>")


def no_classe(ident, *args, pos=None, **kw):
    ponto = f'pos="{pos[0]},{pos[1]}!", ' if pos else ""
    return f'  {ident} [{ponto}label={classe(*args, **kw)}];\n'


def tabela_er(nome, colunas, fundo="#e6edfa"):
    """Tabela do modelo de dados. colunas: lista de (nome, tipo, marca) com marca em PK, FK, UQ, PK+FK ou ''."""
    linhas = [f'<TR><TD COLSPAN="3" BGCOLOR="{fundo}" CELLPADDING="5"><B>{esc(nome)}</B></TD></TR>']
    for col, tipo, marca in colunas:
        negrito = "PK" in marca
        cor_marca = {"PK": AZUL, "FK": "#8a5a00", "UQ": SUAVE}.get(marca.split("+")[0], SUAVE) if marca else TINTA
        nome_col = f"<B>{esc(col)}</B>" if negrito else (f"<I>{esc(col)}</I>" if "FK" in marca else esc(col))
        linhas.append(
            f'<TR><TD PORT="w_{col}" ALIGN="LEFT" CELLPADDING="3" WIDTH="30"><FONT POINT-SIZE="9.5" COLOR="{cor_marca}"><B>{esc(marca) or "&#160;"}</B></FONT></TD>'
            f'<TD ALIGN="LEFT" CELLPADDING="3" PORT="{col}">{nome_col}</TD>'
            f'<TD PORT="e_{col}" ALIGN="LEFT" CELLPADDING="3"><FONT POINT-SIZE="9.5" COLOR="{SUAVE}">{esc(tipo)}</FONT></TD></TR>')
    return ('<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" COLOR="' + AZUL + '" BGCOLOR="white">'
            + "".join(linhas) + "</TABLE>>")


CABECALHO = f'''
  graph [fontname="{FONTE}", fontsize=12, bgcolor="white", pad=0.25];
  node  [fontname="{FONTE}", fontsize=11.5, shape=plain, fontcolor="{TINTA}"];
  edge  [fontname="{FONTE}", fontsize=11.5, color="{TINTA}", fontcolor="{SUAVE}", arrowsize=0.8, labelfontname="{FONTE}", labelfontsize=12.5, labelfontcolor="{TINTA}"];
'''


def rotulo(texto, tam=11.5, cor=SUAVE):
    """Rótulo de ligação com fundo branco, para a linha não passar por cima do texto."""
    corpo = "<BR/>".join(esc(l) for l in texto.split("\n"))
    return (f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2" BGCOLOR="white">'
            f'<TR><TD><FONT POINT-SIZE="{tam}" COLOR="{cor}">{corpo}</FONT></TD></TR></TABLE>>')
