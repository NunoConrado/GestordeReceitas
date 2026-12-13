"""GesRec: gestão de receitas de máquina (protótipo funcional)."""
import secrets

from flask import Flask, abort, flash, g, redirect, render_template, request, url_for

from . import config as cfg
from . import db, seguranca, util
from .erros import NaoEncontrado
from .servicos import receitas as srv_receitas

CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")


def create_app(sobrepor=None):
    app = Flask(__name__)
    app.config.update(cfg.ler_configuracao())
    if sobrepor:
        app.config.update(sobrepor)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=app.config["COOKIE_SEGURO"], MAX_CONTENT_LENGTH=256 * 1024,
        JSON_AS_ASCII=False,
    )
    if app.config["SECRET_KEY"] == "chave-de-desenvolvimento-trocar" and app.config["COOKIE_SEGURO"]:
        raise RuntimeError("Defina GESREC_SECRET_KEY antes de pôr a aplicação em produção.")

    app.teardown_appcontext(db.fechar_bd)
    app.before_request(seguranca.carregar_utilizador)
    app.before_request(seguranca.verificar_csrf)

    # Filtros e funções usados nos modelos
    app.jinja_env.filters.update(num=util.fmt_num, dt=util.fmt_dt, data=util.fmt_data)
    app.jinja_env.globals.update(
        csrf_token=seguranca.token_csrf, pode=seguranca.pode, PERFIS=seguranca.PERFIS, MENUS=seguranca.MENUS,
        ESTADOS=srv_receitas.ESTADOS, pos_faixa=srv_receitas.posicao_na_faixa, secao=seguranca.secao,
    )

    from .vistas import acesso, cadastros, consultas, producao, receitas
    for modulo in (acesso, cadastros, receitas, producao, consultas):
        app.register_blueprint(modulo.bp)

    @app.after_request
    def cabecalhos(resposta):
        resposta.headers["Content-Security-Policy"] = CSP
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        resposta.headers["X-Frame-Options"] = "DENY"
        resposta.headers["Referrer-Policy"] = "same-origin"
        resposta.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if request.endpoint != "static":
            resposta.headers["Cache-Control"] = "no-store"
        if app.config["COOKIE_SEGURO"]:
            resposta.headers["Strict-Transport-Security"] = "max-age=31536000"
        return resposta

    @app.errorhandler(NaoEncontrado)
    def nao_encontrado(erro):
        return render_template("erro.html", codigo=404, titulo="Não encontrado", texto=str(erro)), 404

    for codigo, titulo, texto in (
            (400, "Pedido inválido", "O pedido não pôde ser tratado. Volte atrás e tente outra vez."),
            (403, "Sem permissão", "O seu perfil não permite esta operação."),
            (404, "Não encontrado", "A página que procura não existe."),
            (413, "Pedido demasiado grande", "O pedido excede o tamanho permitido."),
            (500, "Erro no servidor", "Ocorreu um erro inesperado. Nada foi gravado a meio.")):
        def tratar(erro, codigo=codigo, titulo=titulo, texto=texto):
            detalhe = getattr(erro, "description", None)
            if codigo == 400 and detalhe and "formulário" in detalhe:
                texto = detalhe
            return render_template("erro.html", codigo=codigo, titulo=titulo, texto=texto), codigo
        app.register_error_handler(codigo, tratar)
    return app
