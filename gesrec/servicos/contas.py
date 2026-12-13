"""Contas de utilizador: autenticação (UC01) e administração (UC02)."""
import re

from .. import seguranca
from ..erros import ErroRegra, NaoEncontrado
from ..util import like, paginacao, texto_obrigatorio
from . import auditoria

EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
USERNAME = re.compile(r"[a-z0-9._-]{3,30}")


def autenticar(bd, config, username, password):
    """Valida as credenciais. Devolve o utilizador ou levanta ErroRegra (RF01, RS03)."""
    username = (username or "").strip().lower()
    generico = ErroRegra("Nome de utilizador ou palavra-passe incorretos.")
    u = bd.um("SELECT *, (bloqueado_ate IS NOT NULL AND bloqueado_ate > NOW()) AS bloqueado "
              "FROM utilizador WHERE username = %s", (username,))
    if u is None:
        with bd.transacao():
            auditoria.registar(bd, None, "LOGIN_FALHADO", "UTILIZADOR", None,
                               f"Utilizador desconhecido: {username[:30]}")
        raise generico
    if u["bloqueado"]:
        raise ErroRegra("Conta bloqueada por tentativas falhadas. Tente outra vez dentro de alguns minutos.")
    if not seguranca.verificar_password(password or "", u["password_hash"]):
        with bd.transacao():
            bd.exec("UPDATE utilizador SET tentativas_falhadas = tentativas_falhadas + 1 WHERE id_utilizador = %s",
                    (u["id_utilizador"],))
            auditoria.registar(bd, u["id_utilizador"], "LOGIN_FALHADO", "UTILIZADOR", u["id_utilizador"],
                               "Palavra-passe incorreta")
            if u["tentativas_falhadas"] + 1 >= config["BLOQUEIO_TENTATIVAS"]:
                bd.exec("UPDATE utilizador SET bloqueado_ate = NOW() + INTERVAL %s MINUTE, tentativas_falhadas = 0 "
                        "WHERE id_utilizador = %s", (config["BLOQUEIO_MINUTOS"], u["id_utilizador"]))
                auditoria.registar(bd, u["id_utilizador"], "BLOQUEIO", "UTILIZADOR", u["id_utilizador"],
                                   f"Conta bloqueada durante {config['BLOQUEIO_MINUTOS']} minutos")
        raise generico
    if not u["ativo"]:
        raise ErroRegra("Esta conta está desativada. Fale com o administrador.")
    with bd.transacao():
        bd.exec("UPDATE utilizador SET tentativas_falhadas = 0, bloqueado_ate = NULL WHERE id_utilizador = %s",
                (u["id_utilizador"],))
        auditoria.registar(bd, u["id_utilizador"], "LOGIN", "UTILIZADOR", u["id_utilizador"])
    return u


def alterar_password(bd, utilizador, atual, nova, confirmacao):
    """RF03: o utilizador muda a própria palavra-passe."""
    u = bd.um("SELECT password_hash FROM utilizador WHERE id_utilizador = %s", (utilizador["id_utilizador"],))
    if not seguranca.verificar_password(atual or "", u["password_hash"]):
        raise ErroRegra("A palavra-passe atual não está certa.", campo="atual")
    if nova != confirmacao:
        raise ErroRegra("A confirmação não é igual à nova palavra-passe.", campo="confirmacao")
    seguranca.validar_politica(nova)
    with bd.transacao():
        bd.exec("UPDATE utilizador SET password_hash = %s WHERE id_utilizador = %s",
                (seguranca.gerar_hash(nova), utilizador["id_utilizador"]))
        auditoria.registar(bd, utilizador["id_utilizador"], "ALTERAR_PASSWORD", "UTILIZADOR",
                           utilizador["id_utilizador"])


# ------------------------------------------------------------- administração

def listar(bd, q="", perfil="", pagina=1, por_pagina=15):
    onde, params = ["1 = 1"], []
    if q:
        onde.append("(nome LIKE %s OR username LIKE %s OR email LIKE %s)")
        params += [like(q)] * 3
    if perfil:
        onde.append("perfil = %s")
        params.append(perfil)
    cond = " AND ".join(onde)
    pag = paginacao(bd.contar("SELECT COUNT(*) AS n FROM utilizador WHERE " + cond, params), pagina, por_pagina)
    itens = bd.todos("SELECT id_utilizador, nome, username, email, perfil, ativo, "
                     "(bloqueado_ate IS NOT NULL AND bloqueado_ate > NOW()) AS bloqueado "
                     "FROM utilizador WHERE " + cond + " ORDER BY nome LIMIT %s OFFSET %s",
                     params + [por_pagina, pag["offset"]])
    return itens, pag


def obter(bd, id_utilizador):
    u = bd.um("SELECT id_utilizador, nome, username, email, perfil, ativo, criado_em, "
              "(bloqueado_ate IS NOT NULL AND bloqueado_ate > NOW()) AS bloqueado "
              "FROM utilizador WHERE id_utilizador = %s", (id_utilizador,))
    if not u:
        raise NaoEncontrado("Utilizador não encontrado.")
    return u


def _validar(nome, email, perfil):
    nome = texto_obrigatorio(nome, "o nome", 100, minimo=2)
    email = texto_obrigatorio(email, "o e-mail", 120).lower()
    if not EMAIL.fullmatch(email):
        raise ErroRegra("O e-mail não é válido.", campo="email")
    if perfil not in seguranca.PERFIS:
        raise ErroRegra("Escolha um perfil.", campo="perfil")
    return nome, email, perfil


def criar(bd, ator, nome, username, email, perfil, password):
    nome, email, perfil = _validar(nome, email, perfil)
    username = (username or "").strip().lower()
    if not USERNAME.fullmatch(username):
        raise ErroRegra("O nome de utilizador tem de ter entre 3 e 30 letras minúsculas, números, ponto, hífen ou sublinhado.",
                        campo="username")
    seguranca.validar_politica(password or "")
    with bd.transacao():
        novo = bd.exec("INSERT INTO utilizador (nome, username, email, password_hash, perfil) "
                       "VALUES (%s, %s, %s, %s, %s)", (nome, username, email, seguranca.gerar_hash(password), perfil))
        auditoria.registar(bd, ator["id_utilizador"], "CRIAR", "UTILIZADOR", novo, f"Conta {username} ({perfil})")
    return novo


def editar(bd, ator, id_utilizador, nome, email, perfil, ativo, nova_password=""):
    """RF02: edita, ativa/desativa e muda o perfil. Não se apaga (RN16)."""
    atual = obter(bd, id_utilizador)
    nome, email, perfil = _validar(nome, email, perfil)
    if id_utilizador == ator["id_utilizador"] and (perfil != atual["perfil"] or not ativo):
        raise ErroRegra("Não pode mudar o seu próprio perfil nem desativar a sua própria conta.")
    if nova_password:
        seguranca.validar_politica(nova_password)
    with bd.transacao():
        bd.exec("UPDATE utilizador SET nome = %s, email = %s, perfil = %s, ativo = %s WHERE id_utilizador = %s",
                (nome, email, perfil, bool(ativo), id_utilizador))
        auditoria.registar(bd, ator["id_utilizador"], "EDITAR", "UTILIZADOR", id_utilizador, f"Conta {atual['username']}")
        if perfil != atual["perfil"]:
            auditoria.registar(bd, ator["id_utilizador"], "MUDAR_PERFIL", "UTILIZADOR", id_utilizador,
                               f"{atual['perfil']} para {perfil}")
        if bool(ativo) != bool(atual["ativo"]):
            auditoria.registar(bd, ator["id_utilizador"], "ATIVAR" if ativo else "DESATIVAR", "UTILIZADOR",
                               id_utilizador, f"Conta {atual['username']}")
        if nova_password:
            bd.exec("UPDATE utilizador SET password_hash = %s, tentativas_falhadas = 0, bloqueado_ate = NULL "
                    "WHERE id_utilizador = %s", (seguranca.gerar_hash(nova_password), id_utilizador))
            auditoria.registar(bd, ator["id_utilizador"], "REPOR_PASSWORD", "UTILIZADOR", id_utilizador,
                               f"Conta {atual['username']}")
