"""Máquinas (UC03) e parâmetros (UC04)."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from .. import seguranca
from ..db import obter_bd
from ..erros import ErroRegra
from ..servicos import cadastros
from ..util import inteiro_ou

bp = Blueprint("cadastros", __name__)


@bp.route("/maquinas")
@seguranca.requer("maquinas")
def maquinas():
    itens, pag = cadastros.listar_maquinas(obter_bd(), request.args.get("q", ""), request.args.get("estado", ""),
                                           inteiro_ou(request.args.get("pagina")), current_app.config["ITENS_POR_PAGINA"])
    return render_template("maquinas.html", itens=itens, pag=pag, q=request.args.get("q", ""),
                           estado=request.args.get("estado", ""), estados=cadastros.ESTADOS_MAQUINA)


@bp.route("/maquinas/nova", methods=["GET", "POST"])
@seguranca.requer("maquinas")
def maquina_nova():
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            cadastros.criar_maquina(obter_bd(), g.utilizador, f.get("codigo"), f.get("designacao"), f.get("tipo"),
                                    f.get("localizacao"), f.get("estado", "ATIVA"))
        except ErroRegra as e:
            erro = e
        else:
            flash("Máquina criada.", "ok")
            return redirect(url_for("cadastros.maquinas"))
    return render_template("maquina_form.html", m=None, f=f, erro=erro, estados=cadastros.ESTADOS_MAQUINA), (422 if erro else 200)


@bp.route("/maquinas/<int:id_maquina>", methods=["GET", "POST"])
@seguranca.requer("maquinas")
def maquina_editar(id_maquina):
    bd = obter_bd()
    m = cadastros.obter_maquina(bd, id_maquina)
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            cadastros.editar_maquina(bd, g.utilizador, id_maquina, f.get("codigo"), f.get("designacao"), f.get("tipo"),
                                     f.get("localizacao"), f.get("estado"))
        except ErroRegra as e:
            erro = e
        else:
            flash("Alterações guardadas.", "ok")
            return redirect(url_for("cadastros.maquinas"))
    return render_template("maquina_form.html", m=m, f=f, erro=erro, estados=cadastros.ESTADOS_MAQUINA), (422 if erro else 200)


@bp.route("/parametros")
@seguranca.requer("parametros")
def parametros():
    itens, pag = cadastros.listar_parametros(obter_bd(), request.args.get("q", ""),
                                             inteiro_ou(request.args.get("pagina")), current_app.config["ITENS_POR_PAGINA"])
    return render_template("parametros.html", itens=itens, pag=pag, q=request.args.get("q", ""))


@bp.route("/parametros/novo", methods=["GET", "POST"])
@seguranca.requer("parametros")
def parametro_novo():
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            cadastros.criar_parametro(obter_bd(), g.utilizador, f.get("nome"), f.get("unidade"),
                                      f.get("limite_abs_min"), f.get("limite_abs_max"))
        except ErroRegra as e:
            erro = e
        else:
            flash("Parâmetro criado.", "ok")
            return redirect(url_for("cadastros.parametros"))
    return render_template("parametro_form.html", p=None, f=f, erro=erro), (422 if erro else 200)


@bp.route("/parametros/<int:id_parametro>", methods=["GET", "POST"])
@seguranca.requer("parametros")
def parametro_editar(id_parametro):
    bd = obter_bd()
    p = cadastros.obter_parametro(bd, id_parametro)
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            cadastros.editar_parametro(bd, g.utilizador, id_parametro, f.get("nome"), f.get("unidade"),
                                       f.get("limite_abs_min"), f.get("limite_abs_max"), f.get("ativo") == "1")
        except ErroRegra as e:
            erro = e
        else:
            flash("Alterações guardadas.", "ok")
            return redirect(url_for("cadastros.parametros"))
    return render_template("parametro_form.html", p=p, f=f, erro=erro), (422 if erro else 200)
