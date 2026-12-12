"""Autenticação, sessões, permissões e proteção contra CSRF (secção 2.3 do relatório)."""
import hmac
import re
import secrets
import time
from functools import wraps

import bcrypt
from flask import abort, current_app, flash, g, redirect, request, session, url_for

from .db import obter_bd
from .erros import ErroRegra

PERFIS = {
    "OPERADOR": "Operador",
    "TECNICO": "Técnico de Processo",
    "APROVADOR": "Aprovador (Qualidade)",
    "ADMIN": "Administrador",
}

# Matriz de permissões (secção 3.3 do relatório). É aplicada no servidor, em cada pedido (RS04).
PERMISSOES = {
    "utilizadores": {"ADMIN"},
    "maquinas": {"TECNICO", "ADMIN"},
    "parametros": {"TECNICO"},
    "receitas.ver": {"TECNICO", "APROVADOR"},
    "receitas.gerir": {"TECNICO"},
    "versoes.editar": {"TECNICO"},
    "versoes.submeter": {"TECNICO"},
    "versoes.decidir": {"APROVADOR"},
    "versoes.obsoletar": {"TECNICO", "APROVADOR"},
    "versoes.comparar": {"TECNICO", "APROVADOR"},
    "atribuicoes.gerir": {"TECNICO"},
    "operador": {"OPERADOR"},
    "auditoria": {"APROVADOR", "ADMIN"},
    "exportar": {"TECNICO", "APROVADOR", "ADMIN"},
}

# Menu de cada perfil (RI02): as opções não permitidas nem aparecem.
MENUS = {
    "OPERADOR": [("producao.operador", "Receita da máquina"), ("producao.execucoes", "Os meus lotes")],
    "TECNICO": [("receitas.lista", "Receitas"), ("producao.atribuicoes", "Atribuições"),
                ("cadastros.maquinas", "Máquinas"), ("cadastros.parametros", "Parâmetros")],
    "APROVADOR": [("receitas.aprovacoes", "Aprovações"), ("receitas.lista", "Receitas"),
                  ("producao.lotes", "Lotes"), ("consultas.auditoria_lista", "Auditoria")],
    "ADMIN": [("acesso.utilizadores", "Utilizadores"), ("cadastros.maquinas", "Máquinas"),
              ("producao.lotes", "Lotes"), ("consultas.auditoria_lista", "Auditoria")],
}


def pode(permissao, utilizador=None):
    utilizador = utilizador or g.get("utilizador")
    return bool(utilizador) and utilizador["perfil"] in PERMISSOES.get(permissao, set())


# --------------------------------------------------------------- palavras-passe

def validar_politica(password):
    """RS03: pelo menos 10 caracteres, com letras e números."""
    if len(password) < 10:
        raise ErroRegra("A palavra-passe precisa de pelo menos 10 caracteres.")
    if len(password.encode("utf-8")) > 72:
        raise ErroRegra("A palavra-passe pode ter no máximo 72 caracteres.")
    if not re.search(r"[A-Za-zÀ-ÿ]", password) or not re.search(r"\d", password):
        raise ErroRegra("A palavra-passe precisa de letras e de números.")


def gerar_hash(password):
    """RS02: guarda-se só o resumo criptográfico (bcrypt, com sal)."""
    rondas = current_app.config["BCRYPT_ROUNDS"]
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rondas)).decode("ascii")


def verificar_password(password, resumo):
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], resumo.encode("ascii"))
    except ValueError:
        return False


# --------------------------------------------------------------------- sessão

def iniciar_sessao(id_utilizador):
    session.clear()  # evita a fixação de sessão
    session["uid"] = id_utilizador
    session["ultimo"] = time.time()
    session["csrf"] = secrets.token_urlsafe(32)


def carregar_utilizador():
    """Corre antes de cada pedido: confirma a sessão e carrega o utilizador atual."""
    g.utilizador = None
    uid = session.get("uid")
    if not uid:
        return
    agora = time.time()
    if agora - session.get("ultimo", 0) > current_app.config["SESSAO_MINUTOS"] * 60:  # RS06
        session.clear()
        flash("A sessão terminou por inatividade. Entre outra vez.", "aviso")
        return
    u = obter_bd().um("SELECT id_utilizador, nome, username, email, perfil, ativo "
                      "FROM utilizador WHERE id_utilizador = %s", (uid,))
    if not u or not u["ativo"]:
        session.clear()
        return
    session["ultimo"] = agora
    g.utilizador = u


def token_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def verificar_csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        enviado = request.form.get("csrf") or request.headers.get("X-CSRF-Token", "")
        esperado = session.get("csrf", "")
        if not esperado or not hmac.compare_digest(str(enviado), esperado):
            abort(400, "O formulário expirou ou não é válido. Volte atrás e tente outra vez.")


def destino_seguro(destino):
    """Só aceita caminhos locais, para o «proximo» do início de sessão não levar a outro site."""
    if destino and destino.startswith("/") and not destino.startswith("//") and "\\" not in destino:
        return destino
    return None


# Para o menu: página de detalhe -> separador a que pertence
SECAO = {
    "receitas.detalhe": "receitas.lista", "receitas.nova": "receitas.lista", "receitas.editar": "receitas.lista",
    "receitas.versao": "receitas.lista", "receitas.versao_editar": "receitas.lista",
    "receitas.comparar": "receitas.lista", "receitas.versao_enviar": "receitas.lista",
    "cadastros.maquina_nova": "cadastros.maquinas", "cadastros.maquina_editar": "cadastros.maquinas",
    "cadastros.parametro_novo": "cadastros.parametros", "cadastros.parametro_editar": "cadastros.parametros",
    "acesso.utilizador_novo": "acesso.utilizadores", "acesso.utilizador_editar": "acesso.utilizadores",
    "producao.operador_maquina": "producao.operador", "producao.lote": "producao.lotes",
}


def secao(endpoint):
    return SECAO.get(endpoint, endpoint)


# ----------------------------------------------------------------- decoradores

def requer_login(vista):
    @wraps(vista)
    def envolvida(*args, **kwargs):
        if g.get("utilizador") is None:  # RS01
            proximo = destino_seguro(request.full_path.rstrip("?")) if request.method == "GET" else None
            return redirect(url_for("acesso.entrar", proximo=proximo))
        return vista(*args, **kwargs)
    return envolvida


def requer(*permissoes):
    """O utilizador tem de estar autenticado e ter pelo menos uma das permissões (RS04)."""
    def decorador(vista):
        @wraps(vista)
        @requer_login
        def envolvida(*args, **kwargs):
            if not any(pode(p) for p in permissoes):
                abort(403)
            return vista(*args, **kwargs)
        return envolvida
    return decorador
