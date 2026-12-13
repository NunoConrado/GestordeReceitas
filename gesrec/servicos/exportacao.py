"""Exportações: CSV (RF28) e PDF (RF29). O CSV usa «;» e vírgula decimal, para abrir direto no Excel em português."""
import csv
import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..util import fmt_dt, fmt_num

BOM = "﻿"
_PERIGOSOS = ("=", "+", "-", "@", "\t", "\r")


def _celula(valor):
    """Evita que o Excel execute como fórmula um texto que comece por =, +, - ou @."""
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return fmt_dt(valor)
    texto = fmt_num(valor) if hasattr(valor, "as_tuple") else str(valor)
    if texto and texto[0] in _PERIGOSOS and not _e_numero(texto):
        return "'" + texto
    return texto


def _e_numero(texto):
    try:
        float(texto.replace(",", "."))
        return True
    except ValueError:
        return False


def csv_bytes(cabecalho, linhas):
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(cabecalho)
    for linha in linhas:
        escritor.writerow([_celula(v) for v in linha])
    return (BOM + saida.getvalue()).encode("utf-8")


def csv_versao(v, linhas):
    cab = ["Receita", "Versão", "Estado", "Parâmetro", "Unidade", "Mínimo", "Nominal", "Máximo"]
    dados = [(v["receita_codigo"], v["numero_versao"], v["estado"], l["parametro"], l["unidade"],
              l["valor_min"], l["valor_nominal"], l["valor_max"]) for l in linhas]
    return csv_bytes(cab, dados)


def csv_lotes(lotes):
    cab = ["Lote", "Máquina", "Receita", "Versão", "Operador", "Início", "Fim", "Estado", "Quantidade", "Observações"]
    dados = [(l["codigo_lote"], l["maquina"], l["receita"], l["numero_versao"], l["operador"], l["inicio"], l["fim"],
              l["estado"], l["quantidade"], l["observacoes"]) for l in lotes]
    return csv_bytes(cab, dados)


def csv_auditoria(registos):
    cab = ["Quando", "Utilizador", "Ação", "Entidade", "Id", "Detalhe"]
    dados = [(r["quando"], r["utilizador"] or "(desconhecido)", r["acao"], r["entidade"], r["id_entidade"], r["detalhe"])
             for r in registos]
    return csv_bytes(cab, dados)


# ------------------------------------------------------------------------ PDF

AZUL = colors.HexColor("#1f3f8f")
CINZA = colors.HexColor("#4d5d6b")
LINHA = colors.HexColor("#b9c3cc")
FUNDO = colors.HexColor("#e9edf0")
ESTADOS_PT = {"RASCUNHO": "Rascunho", "EM_REVISAO": "Em revisão", "APROVADA": "Aprovada", "REJEITADA": "Rejeitada",
              "OBSOLETA": "Obsoleta", "EM_CURSO": "Em curso", "CONCLUIDA": "Concluída", "INTERROMPIDA": "Interrompida"}


def _estilos():
    base = ParagraphStyle("base", fontName="Helvetica", fontSize=9.5, leading=13)
    return {
        "base": base,
        "titulo": ParagraphStyle("titulo", parent=base, fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=AZUL),
        "sub": ParagraphStyle("sub", parent=base, fontSize=10.5, textColor=CINZA),
        "h2": ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=11, spaceBefore=10, spaceAfter=4),
        "peq": ParagraphStyle("peq", parent=base, fontSize=8, leading=10, textColor=CINZA),
        "cel": ParagraphStyle("cel", parent=base, fontSize=9, leading=11),
    }


def _rodape(utilizador):
    def desenhar(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(CINZA)
        canvas.drawString(18 * mm, 10 * mm, f"GesRec · gerado em {fmt_dt(datetime.now())} por {utilizador}")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Página {doc.page}")
        canvas.restoreState()
    return desenhar


def _tabela(dados, larguras, alinhar_direita=()):
    t = Table(dados, colWidths=larguras, repeatRows=1)
    estilo = [("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
              ("BACKGROUND", (0, 0), (-1, 0), FUNDO), ("LINEBELOW", (0, 0), (-1, 0), 0.8, AZUL),
              ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINHA), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    for col in alinhar_direita:
        estilo.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
    t.setStyle(TableStyle(estilo))
    return t


def _dados_chave_valor(pares, st):
    linhas = [[Paragraph(f"<b>{escape(k)}</b>", st["cel"]), Paragraph(escape(str(v)), st["cel"])] for k, v in pares]
    t = Table(linhas, colWidths=[42 * mm, 130 * mm])
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINHA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def pdf_ficha_versao(v, linhas, maquinas, utilizador):
    """Ficha da versão: o que é, quem a criou e aprovou e os valores de cada parâmetro."""
    st = _estilos()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=18 * mm, title=f"Ficha da receita {v['receita_codigo']} versão {v['numero_versao']}",
                            author="GesRec")
    el = [Paragraph(f"Receita {escape(v['receita_codigo'])}, versão {v['numero_versao']}", st["titulo"]),
          Paragraph(escape(v["receita_nome"]), st["sub"]), Spacer(1, 6 * mm)]
    pares = [("Produto", v["produto"]), ("Estado", ESTADOS_PT.get(v["estado"], v["estado"])),
             ("Criada por", f"{v['criador']}, em {fmt_dt(v['criada_em'])}")]
    if v["submetida_em"]:
        pares.append(("Submetida em", fmt_dt(v["submetida_em"])))
    if v["aprovador"]:
        rotulo = "Rejeitada por" if v["estado"] == "REJEITADA" else "Aprovada por"
        pares.append((rotulo, f"{v['aprovador']}, em {fmt_dt(v['decidida_em'])}"))
    if v["comentario_decisao"]:
        pares.append(("Comentário", v["comentario_decisao"]))
    if v["estado"] == "OBSOLETA":
        pares.append(("Obsoleta em", f"{fmt_dt(v['obsoleta_em'])}: {v['motivo_obsolescencia']}"))
    if v["notas"]:
        pares.append(("Notas", v["notas"]))
    if maquinas:
        pares.append(("Em uso nas máquinas", ", ".join(m["codigo"] for m in maquinas)))
    el += [_dados_chave_valor(pares, st), Paragraph("Parâmetros", st["h2"])]
    dados = [["Parâmetro", "Unidade", "Mínimo", "Nominal", "Máximo"]]
    dados += [[Paragraph(escape(l["parametro"]), st["cel"]), l["unidade"], fmt_num(l["valor_min"]),
               fmt_num(l["valor_nominal"]), fmt_num(l["valor_max"])] for l in linhas]
    if len(dados) == 1:
        dados.append(["(sem parâmetros)", "", "", "", ""])
    el.append(_tabela(dados, [64 * mm, 22 * mm, 28 * mm, 28 * mm, 28 * mm], alinhar_direita=(2, 3, 4)))
    el += [Spacer(1, 12 * mm), Paragraph("Este documento é uma cópia de consulta. Vale sempre o estado registado no sistema.",
                                         st["peq"])]
    doc.build(el, onFirstPage=_rodape(utilizador), onLaterPages=_rodape(utilizador))
    return buf.getvalue()


def pdf_relatorio_lote(cab, parametros, utilizador):
    """Relatório de rastreabilidade de um lote (RF27, RF29)."""
    st = _estilos()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=18 * mm, title=f"Relatório do lote {cab['codigo_lote']}", author="GesRec")
    el = [Paragraph(f"Lote {escape(cab['codigo_lote'])}", st["titulo"]),
          Paragraph(f"{escape(cab['receita'])}, versão {cab['numero_versao']}: {escape(cab['receita_nome'])}", st["sub"]),
          Spacer(1, 6 * mm)]
    pares = [("Máquina", cab["maquina"]), ("Estado do lote", ESTADOS_PT.get(cab["estado_execucao"], cab["estado_execucao"])),
             ("Início", fmt_dt(cab["inicio"])), ("Fim", fmt_dt(cab["fim"])),
             ("Quantidade produzida", "" if cab["quantidade"] is None else f"{cab['quantidade']} peças"),
             ("Operador", cab["operador"]),
             ("Versão aprovada por", f"{cab['aprovador']}, em {fmt_dt(cab['aprovada_em'])}" if cab["aprovador"] else "—")]
    if cab["observacoes"]:
        pares.append(("Observações", cab["observacoes"]))
    el += [_dados_chave_valor(pares, st), Paragraph("Valores da receita usada neste lote", st["h2"])]
    dados = [["Parâmetro", "Unidade", "Mínimo", "Nominal", "Máximo"]]
    dados += [[Paragraph(escape(p["parametro"]), st["cel"]), p["unidade"], fmt_num(p["valor_min"]),
               fmt_num(p["valor_nominal"]), fmt_num(p["valor_max"])] for p in parametros]
    el.append(_tabela(dados, [64 * mm, 22 * mm, 28 * mm, 28 * mm, 28 * mm], alinhar_direita=(2, 3, 4)))
    doc.build(el, onFirstPage=_rodape(utilizador), onLaterPages=_rodape(utilizador))
    return buf.getvalue()


def payload_maquina(v, linhas, maquina):
    """RI13: a mensagem que seria enviada à máquina (simulada, mostra o formato)."""
    return {
        "maquina": maquina,
        "receita": v["receita_codigo"],
        "versao": v["numero_versao"],
        "produto": v["produto"],
        "parametros": [{"nome": l["parametro"], "unidade": l["unidade"], "nominal": float(l["valor_nominal"]),
                        "minimo": float(l["valor_min"]), "maximo": float(l["valor_max"])} for l in linhas],
    }
