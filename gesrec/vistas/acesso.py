"""Início e fim de sessão, conta própria (UC01) e gestão de utilizadores (UC02)."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from .. import seguranca
from ..db import obter_bd
from ..erros import ErroRegra
from ..servicos import contas
from ..util import inteiro_ou

bp = Blueprint("acesso", __name__)


@bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    if g.utilizador:
        return redirect(url_for("consultas.painel"))
    erro, username = None, ""
    if request.method == "POST":
        username = request.form.get("username", "")
        try:
            u = contas.autenticar(obter_bd(), current_app.config, username, request.form.get("password", ""))
        except ErroRegra as e:
            erro = e.mensagem
        else:
            seguranca.iniciar_sessao(u["id_utilizador"])
            return redirect(seguranca.destino_seguro(request.args.get("proximo")) or url_for("consultas.painel"))
    return render_template("entrar.html", erro=erro, username=username), (401 if erro else 200)


@bp.route("/sair", methods=["POST"])
@seguranca.requer_login
def sair():
    session.clear()
    flash("Sessão terminada.", "ok")
    return redirect(url_for("acesso.entrar"))


@bp.route("/conta", methods=["GET", "POST"])
@seguranca.requer_login
def conta():
    erro = campo = None
    if request.method == "POST":
        try:
            contas.alterar_password(obter_bd(), g.utilizador, request.form.get("atual"),
                                    request.form.get("nova"), request.form.get("confirmacao"))
        except ErroRegra as e:
            erro, campo = e.mensagem, e.campo
        else:
            flash("Palavra-passe alterada.", "ok")
            return redirect(url_for("acesso.conta"))
    return render_template("conta.html", erro=erro, campo=campo), (422 if erro else 200)


# ----------------------------------------------------------------- utilizadores

@bp.route("/utilizadores")
@seguranca.requer("utilizadores")
def utilizadores():
    itens, pag = contas.listar(obter_bd(), request.args.get("q", ""), request.args.get("perfil", ""),
                               inteiro_ou(request.args.get("pagina")), current_app.config["ITENS_POR_PAGINA"])
    return render_template("utilizadores.html", itens=itens, pag=pag, q=request.args.get("q", ""),
                           perfil=request.args.get("perfil", ""), perfis=seguranca.PERFIS)


@bp.route("/utilizadores/novo", methods=["GET", "POST"])
@seguranca.requer("utilizadores")
def utilizador_novo():
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            contas.criar(obter_bd(), g.utilizador, f.get("nome"), f.get("username"), f.get("email"),
                         f.get("perfil"), f.get("password"))
        except ErroRegra as e:
            erro = e
        else:
            flash("Utilizador criado.", "ok")
            return redirect(url_for("acesso.utilizadores"))
    return render_template("utilizador_form.html", u=None, f=f, erro=erro, perfis=seguranca.PERFIS), (422 if erro else 200)


@bp.route("/utilizadores/<int:id_utilizador>", methods=["GET", "POST"])
@seguranca.requer("utilizadores")
def utilizador_editar(id_utilizador):
    bd = obter_bd()
    u = contas.obter(bd, id_utilizador)
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            contas.editar(bd, g.utilizador, id_utilizador, f.get("nome"), f.get("email"), f.get("perfil"),
                          f.get("ativo") == "1", f.get("password", ""))
        except ErroRegra as e:
            erro = e
        else:
            flash("Alterações guardadas.", "ok")
            return redirect(url_for("acesso.utilizadores"))
    return render_template("utilizador_form.html", u=u, f=f, erro=erro, perfis=seguranca.PERFIS), (422 if erro else 200)
