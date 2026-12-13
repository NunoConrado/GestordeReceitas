"""Atribuições (UC10), ecrã do operador (UC11) e lotes (UC12, UC14)."""
from flask import Blueprint, Response, current_app, flash, g, redirect, render_template, request, url_for

from .. import seguranca
from ..db import obter_bd
from ..erros import ErroRegra
from ..servicos import exportacao, producao
from ..util import inteiro_ou, parse_data

bp = Blueprint("producao", __name__)


# ------------------------------------------------------------------ atribuições

@bp.route("/atribuicoes")
@seguranca.requer("atribuicoes.gerir")
def atribuicoes():
    bd = obter_bd()
    historico = request.args.get("historico") == "1"
    itens, pag = producao.listar_atribuicoes(bd, so_abertas=not historico,
                                             id_maquina=request.args.get("maquina", type=int),
                                             pagina=inteiro_ou(request.args.get("pagina")),
                                             por_pagina=current_app.config["ITENS_POR_PAGINA"])
    return render_template("atribuicoes.html", itens=itens, pag=pag, historico=historico,
                           maquinas=producao.maquinas_ativas(bd), versoes=producao.versoes_atribuiveis(bd),
                           maquina=request.args.get("maquina", type=int))


@bp.route("/atribuicoes/nova", methods=["POST"])
@seguranca.requer("atribuicoes.gerir")
def atribuir():
    f = request.form
    try:
        producao.atribuir(obter_bd(), g.utilizador, f.get("id_maquina", type=int) or 0,
                          f.get("id_versao", type=int) or 0, f.get("inicio", ""))
        flash("Receita atribuída à máquina.", "ok")
    except ErroRegra as e:
        flash(e.mensagem, "erro")
    return redirect(url_for("producao.atribuicoes"))


@bp.route("/atribuicoes/<int:id_atribuicao>/revogar", methods=["POST"])
@seguranca.requer("atribuicoes.gerir")
def revogar(id_atribuicao):
    try:
        producao.revogar(obter_bd(), g.utilizador, id_atribuicao)
        flash("Atribuição terminada.", "ok")
    except ErroRegra as e:
        flash(e.mensagem, "erro")
    return redirect(url_for("producao.atribuicoes"))


# --------------------------------------------------------------------- operador

@bp.route("/operador")
@seguranca.requer("operador")
def operador():
    return render_template("operador.html", maquinas=producao.maquinas_do_operador(obter_bd()))


@bp.route("/operador/maquina/<int:id_maquina>")
@seguranca.requer("operador")
def operador_maquina(id_maquina):
    bd = obter_bd()
    m, vigentes, lote = producao.receita_da_maquina(bd, id_maquina)
    return render_template("operador_maquina.html", m=m, vigentes=vigentes, lote=lote,
                           sugestao=producao.sugerir_lote(bd))


@bp.route("/operador/iniciar", methods=["POST"])
@seguranca.requer("operador")
def iniciar():
    f = request.form
    id_maquina = f.get("id_maquina", type=int) or 0
    try:
        producao.iniciar_lote(obter_bd(), g.utilizador, f.get("id_atribuicao", type=int) or 0, f.get("codigo_lote", ""))
        flash("Lote iniciado.", "ok")
    except ErroRegra as e:
        flash(e.mensagem, "erro")
    return redirect(url_for("producao.operador_maquina", id_maquina=id_maquina))


@bp.route("/operador/lotes/<int:id_execucao>/terminar", methods=["POST"])
@seguranca.requer("operador")
def terminar(id_execucao):
    f = request.form
    bd = obter_bd()
    id_maquina = producao.obter_execucao(bd, id_execucao)["id_maquina"]
    try:
        if f.get("resultado") == "interromper":
            producao.interromper_lote(bd, g.utilizador, id_execucao, f.get("observacoes", ""))
            flash("Lote interrompido.", "ok")
        else:
            producao.concluir_lote(bd, g.utilizador, id_execucao, f.get("quantidade", ""), f.get("observacoes", ""))
            flash("Lote concluído.", "ok")
    except ErroRegra as e:
        flash(e.mensagem, "erro")
    return redirect(url_for("producao.operador_maquina", id_maquina=id_maquina))


@bp.route("/execucoes")
@seguranca.requer("operador")
def execucoes():
    itens, pag = producao.listar_lotes(obter_bd(), q=request.args.get("q", ""), estado=request.args.get("estado", ""),
                                       apenas_operador=g.utilizador["id_utilizador"],
                                       pagina=inteiro_ou(request.args.get("pagina")),
                                       por_pagina=current_app.config["ITENS_POR_PAGINA"])
    return render_template("execucoes.html", itens=itens, pag=pag, q=request.args.get("q", ""),
                           estado=request.args.get("estado", ""), estados=producao.ESTADOS_EXECUCAO)


# ------------------------------------------------------------------------ lotes

def _filtros_lotes():
    try:
        de, ate = parse_data(request.args.get("de")), parse_data(request.args.get("ate"), fim_do_dia=True)
        return de, ate, None
    except ErroRegra as e:
        return None, None, e.mensagem


@bp.route("/lotes")
@seguranca.requer("auditoria", "receitas.ver")
def lotes():
    bd = obter_bd()
    de, ate, erro = _filtros_lotes()
    if erro:
        flash(erro, "erro")
    itens, pag = producao.listar_lotes(bd, q=request.args.get("q", ""), estado=request.args.get("estado", ""),
                                       id_maquina=request.args.get("maquina", type=int), de=de, ate=ate,
                                       pagina=inteiro_ou(request.args.get("pagina")),
                                       por_pagina=current_app.config["ITENS_POR_PAGINA"])
    from ..servicos import cadastros
    return render_template("lotes.html", itens=itens, pag=pag, q=request.args.get("q", ""),
                           estado=request.args.get("estado", ""), estados=producao.ESTADOS_EXECUCAO,
                           maquinas=cadastros.listar_maquinas(bd, por_pagina=1000)[0],
                           maquina=request.args.get("maquina", type=int), de=request.args.get("de", ""),
                           ate=request.args.get("ate", ""))


@bp.route("/lotes/exportar.csv")
@seguranca.requer("auditoria", "receitas.ver")
def lotes_csv():
    de, ate, _ = _filtros_lotes()
    itens, _p = producao.listar_lotes(obter_bd(), q=request.args.get("q", ""), estado=request.args.get("estado", ""),
                                      id_maquina=request.args.get("maquina", type=int), de=de, ate=ate, por_pagina=None)
    return Response(exportacao.csv_lotes(itens), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="lotes.csv"'})


@bp.route("/lotes/<codigo>")
@seguranca.requer("auditoria", "receitas.ver")
def lote(codigo):
    cab, params = producao.rastreabilidade(obter_bd(), codigo)
    return render_template("lote.html", cab=cab, params=params, estados=producao.ESTADOS_EXECUCAO)


@bp.route("/lotes/<codigo>/relatorio.pdf")
@seguranca.requer("auditoria", "receitas.ver")
def lote_pdf(codigo):
    cab, params = producao.rastreabilidade(obter_bd(), codigo)
    return Response(exportacao.pdf_relatorio_lote(cab, params, g.utilizador["nome"]), mimetype="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="lote-{cab["codigo_lote"]}.pdf"'})
