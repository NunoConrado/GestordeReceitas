"""Registo de auditoria (RF26): quem fez o quê e quando. Só se insere (RN15)."""
from ..util import like, paginacao

ENTIDADES = ["UTILIZADOR", "MAQUINA", "PARAMETRO", "RECEITA", "VERSAO", "ATRIBUICAO", "EXECUCAO"]
ACOES = ["LOGIN", "LOGIN_FALHADO", "BLOQUEIO", "ALTERAR_PASSWORD", "REPOR_PASSWORD",
         "CRIAR", "EDITAR", "ATIVAR", "DESATIVAR", "MUDAR_PERFIL",
         "CRIAR_VERSAO", "EDITAR_VERSAO", "SUBMETER", "APROVAR", "REJEITAR", "OBSOLETAR",
         "ATRIBUIR", "REVOGAR", "INICIAR_LOTE", "CONCLUIR_LOTE", "INTERROMPER_LOTE"]


def registar(bd, id_utilizador, acao, entidade, id_entidade=None, detalhe=None):
    """Acrescenta uma linha à auditoria. Faz parte da transação de quem a chama."""
    bd.exec("INSERT INTO auditoria (id_utilizador, acao, entidade, id_entidade, detalhe) "
            "VALUES (%s, %s, %s, %s, %s)",
            (id_utilizador, acao, entidade, id_entidade, (detalhe or "")[:500] or None))


def _filtros(utilizador, entidade, acao, de, ate, id_entidade=None):
    onde, params = ["1 = 1"], []
    if utilizador:
        onde.append("(u.nome LIKE %s OR u.username LIKE %s)")
        params += [like(utilizador), like(utilizador)]
    if entidade:
        onde.append("a.entidade = %s")
        params.append(entidade)
    if id_entidade:
        onde.append("a.id_entidade = %s")
        params.append(id_entidade)
    if acao:
        onde.append("a.acao = %s")
        params.append(acao)
    if de:
        onde.append("a.quando >= %s")
        params.append(de)
    if ate:
        onde.append("a.quando <= %s")
        params.append(ate)
    return " AND ".join(onde), params


def listar(bd, utilizador="", entidade="", acao="", de=None, ate=None, pagina=1, por_pagina=20,
           id_entidade=None):
    onde, params = _filtros(utilizador, entidade, acao, de, ate, id_entidade)
    base = "FROM auditoria a LEFT JOIN utilizador u ON u.id_utilizador = a.id_utilizador WHERE " + onde
    pag = paginacao(bd.contar("SELECT COUNT(*) AS n " + base, params), pagina, por_pagina) if por_pagina else None
    sql = ("SELECT a.id_auditoria, a.quando, u.nome AS utilizador, u.username, a.acao, a.entidade, "
           "a.id_entidade, a.detalhe " + base + " ORDER BY a.quando DESC, a.id_auditoria DESC")
    if pag:
        sql += " LIMIT %s OFFSET %s"
        params = params + [por_pagina, pag["offset"]]
    return bd.todos(sql, params), pag


def recentes(bd, n=8):
    return bd.todos("SELECT a.quando, u.nome AS utilizador, a.acao, a.entidade, a.detalhe "
                    "FROM auditoria a LEFT JOIN utilizador u ON u.id_utilizador = a.id_utilizador "
                    "ORDER BY a.quando DESC, a.id_auditoria DESC LIMIT %s", (n,))
