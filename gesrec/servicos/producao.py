"""Atribuição de receitas às máquinas (UC10), receita vigente (UC11) e execução de lotes (UC12)."""
from ..erros import ErroRegra, NaoEncontrado
from ..util import codigo_valido, inteiro_positivo, like, paginacao, parse_data_hora, texto_opcional
from . import auditoria

ESTADOS_EXECUCAO = {"EM_CURSO": "Em curso", "CONCLUIDA": "Concluída", "INTERROMPIDA": "Interrompida"}


# ------------------------------------------------------------------ atribuições

_SQL_ATRIB = (
    "SELECT a.id_atribuicao, a.id_maquina, a.id_versao, a.data_inicio, a.data_fim, "
    " (a.data_inicio <= NOW() AND (a.data_fim IS NULL OR a.data_fim > NOW())) AS vigente, "
    " (a.data_inicio > NOW()) AS agendada, (a.data_fim IS NULL OR a.data_fim > NOW()) AS aberta, "
    " m.codigo AS maquina, m.designacao AS maquina_designacao, m.estado AS estado_maquina, "
    " r.id_receita, r.codigo AS receita, r.nome AS receita_nome, v.numero_versao, v.estado AS estado_versao, "
    " u.nome AS atribuidor, "
    " (SELECT COUNT(*) FROM execucao e WHERE e.id_atribuicao = a.id_atribuicao AND e.estado = 'EM_CURSO') AS em_curso "
    "FROM atribuicao a JOIN maquina m ON m.id_maquina = a.id_maquina "
    "JOIN versao_receita v ON v.id_versao = a.id_versao JOIN receita r ON r.id_receita = v.id_receita "
    "JOIN utilizador u ON u.id_utilizador = a.id_atribuidor ")


def listar_atribuicoes(bd, so_abertas=True, id_maquina=None, pagina=1, por_pagina=15):
    onde, params = ["1 = 1"], []
    if so_abertas:
        onde.append("(a.data_fim IS NULL OR a.data_fim > NOW())")
    if id_maquina:
        onde.append("a.id_maquina = %s")
        params.append(id_maquina)
    cond = " AND ".join(onde)
    pag = paginacao(bd.contar("SELECT COUNT(*) AS n FROM atribuicao a WHERE " + cond, params), pagina, por_pagina)
    itens = bd.todos(_SQL_ATRIB + "WHERE " + cond + " ORDER BY m.codigo, a.data_inicio DESC LIMIT %s OFFSET %s",
                     params + [por_pagina, pag["offset"]])
    return itens, pag


def versoes_atribuiveis(bd):
    return bd.todos("SELECT v.id_versao, r.codigo AS receita, r.nome AS receita_nome, v.numero_versao "
                    "FROM versao_receita v JOIN receita r ON r.id_receita = v.id_receita "
                    "WHERE v.estado = 'APROVADA' AND r.ativo = TRUE ORDER BY r.codigo, v.numero_versao DESC")


def maquinas_ativas(bd):
    return bd.todos("SELECT id_maquina, codigo, designacao FROM maquina WHERE estado = 'ATIVA' ORDER BY codigo")


def atribuir(bd, ator, id_maquina, id_versao, inicio=""):
    """RF18: a versão aprovada passa a vigorar na máquina, já ou a partir de uma data (RN09, RN10)."""
    id_maquina, id_versao = int(id_maquina), int(id_versao)
    quando = parse_data_hora(inicio)
    maq = bd.um("SELECT codigo FROM maquina WHERE id_maquina = %s", (id_maquina,))
    ver = bd.um("SELECT r.codigo, v.numero_versao FROM versao_receita v JOIN receita r ON r.id_receita = v.id_receita "
                "WHERE v.id_versao = %s", (id_versao,))
    if not maq or not ver:
        raise NaoEncontrado("Máquina ou versão não encontrada.")
    with bd.transacao():
        if quando:
            novo = bd.exec("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor, data_inicio) "
                           "VALUES (%s, %s, %s, %s)", (id_maquina, id_versao, ator["id_utilizador"], quando))
        else:
            novo = bd.exec("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) VALUES (%s, %s, %s)",
                           (id_maquina, id_versao, ator["id_utilizador"]))
        auditoria.registar(bd, ator["id_utilizador"], "ATRIBUIR", "ATRIBUICAO", novo,
                           f"{ver['codigo']} versão {ver['numero_versao']} em {maq['codigo']}")
    return novo


def revogar(bd, ator, id_atribuicao):
    """RF19: termina a atribuição. Não se revoga com um lote em curso."""
    a = bd.um(_SQL_ATRIB + "WHERE a.id_atribuicao = %s", (id_atribuicao,))
    if not a:
        raise NaoEncontrado("Atribuição não encontrada.")
    if a["em_curso"]:
        raise ErroRegra("Há um lote em curso nesta atribuição. Termine o lote antes de a revogar.")
    with bd.transacao():
        n = bd.atualizar("UPDATE atribuicao SET data_fim = GREATEST(NOW(), data_inicio) "
                         "WHERE id_atribuicao = %s AND data_fim IS NULL", (id_atribuicao,))
        if n != 1:
            raise ErroRegra("RN11: a atribuição já terminou.")
        auditoria.registar(bd, ator["id_utilizador"], "REVOGAR", "ATRIBUICAO", id_atribuicao,
                           f"{a['receita']} versão {a['numero_versao']} em {a['maquina']}")


# ------------------------------------------------------------ receita vigente

def maquinas_do_operador(bd):
    """UC11: máquinas com a receita vigente de cada uma e o lote em curso, se houver."""
    maquinas = bd.todos("SELECT id_maquina, codigo, designacao, tipo, localizacao, estado FROM maquina "
                        "WHERE estado <> 'INATIVA' ORDER BY codigo")
    vigentes = bd.todos("SELECT * FROM vw_receitas_vigentes ORDER BY maquina, receita")
    em_curso = bd.todos("SELECT e.id_execucao, e.codigo_lote, e.inicio, a.id_maquina "
                        "FROM execucao e JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao "
                        "WHERE e.estado = 'EM_CURSO'")
    for m in maquinas:
        m["vigentes"] = [v for v in vigentes if v["id_maquina"] == m["id_maquina"]]
        m["lote"] = next((e for e in em_curso if e["id_maquina"] == m["id_maquina"]), None)
    return maquinas


def receita_da_maquina(bd, id_maquina):
    m = bd.um("SELECT id_maquina, codigo, designacao, tipo, localizacao, estado FROM maquina WHERE id_maquina = %s",
              (id_maquina,))
    if not m:
        raise NaoEncontrado("Máquina não encontrada.")
    vigentes = bd.todos("SELECT * FROM vw_receitas_vigentes WHERE id_maquina = %s ORDER BY receita", (id_maquina,))
    for v in vigentes:
        v["parametros"] = bd.todos(
            "SELECT parametro, unidade, valor_nominal, valor_min, valor_max FROM vw_parametros_versao "
            "WHERE id_versao = %s ORDER BY parametro", (v["id_versao"],))
    lote = bd.um("SELECT e.*, u.nome AS operador, r.codigo AS receita, v.numero_versao "
                 "FROM execucao e JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao "
                 "JOIN versao_receita v ON v.id_versao = a.id_versao JOIN receita r ON r.id_receita = v.id_receita "
                 "JOIN utilizador u ON u.id_utilizador = e.id_operador "
                 "WHERE a.id_maquina = %s AND e.estado = 'EM_CURSO'", (id_maquina,))
    return m, vigentes, lote


# ----------------------------------------------------------------------- lotes

def sugerir_lote(bd):
    """Código de lote seguinte no formato Laamm-nnn (ano, mês e sequência do mês)."""
    prefixo = bd.um("SELECT CONCAT('L', DATE_FORMAT(NOW(), '%y%m'), '-') AS p")["p"]
    ultimo = bd.um("SELECT MAX(CAST(SUBSTRING(codigo_lote, %s) AS UNSIGNED)) AS n FROM execucao "
                   "WHERE codigo_lote REGEXP %s", (len(prefixo) + 1, "^" + prefixo + "[0-9]+$"))
    return f"{prefixo}{(ultimo['n'] or 0) + 1:03d}"


def iniciar_lote(bd, ator, id_atribuicao, codigo_lote):
    """RF21: começa um lote com a receita vigente (RN12, RN14)."""
    codigo = codigo_valido(codigo_lote, "código do lote", 30)
    a = bd.um(_SQL_ATRIB + "WHERE a.id_atribuicao = %s", (id_atribuicao,))
    if not a:
        raise NaoEncontrado("Atribuição não encontrada.")
    with bd.transacao():
        novo = bd.exec("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) VALUES (%s, %s, %s)",
                       (codigo, id_atribuicao, ator["id_utilizador"]))
        auditoria.registar(bd, ator["id_utilizador"], "INICIAR_LOTE", "EXECUCAO", novo,
                           f"{codigo}: {a['receita']} versão {a['numero_versao']} em {a['maquina']}")
    return novo


def obter_execucao(bd, id_execucao):
    e = bd.um("SELECT e.*, a.id_maquina, a.id_versao, m.codigo AS maquina, r.codigo AS receita, v.numero_versao, "
              "u.nome AS operador FROM execucao e JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao "
              "JOIN maquina m ON m.id_maquina = a.id_maquina JOIN versao_receita v ON v.id_versao = a.id_versao "
              "JOIN receita r ON r.id_receita = v.id_receita JOIN utilizador u ON u.id_utilizador = e.id_operador "
              "WHERE e.id_execucao = %s", (id_execucao,))
    if not e:
        raise NaoEncontrado("Lote não encontrado.")
    return e


def concluir_lote(bd, ator, id_execucao, quantidade, observacoes=""):
    """RF22: termina o lote com a quantidade produzida (RN13 torna o registo imutável)."""
    e = obter_execucao(bd, id_execucao)
    qtd = inteiro_positivo(quantidade, "quantidade produzida", maximo=100_000_000)
    obs = texto_opcional(observacoes, "as observações", 300)
    with bd.transacao():
        n = bd.atualizar("UPDATE execucao SET estado = 'CONCLUIDA', quantidade = %s, observacoes = %s "
                         "WHERE id_execucao = %s AND estado = 'EM_CURSO'", (qtd, obs, id_execucao))
        if n != 1:
            raise ErroRegra("RN13: este lote já terminou.")
        auditoria.registar(bd, ator["id_utilizador"], "CONCLUIR_LOTE", "EXECUCAO", id_execucao,
                           f"{e['codigo_lote']}: {qtd} peças")


def interromper_lote(bd, ator, id_execucao, motivo):
    e = obter_execucao(bd, id_execucao)
    obs = texto_opcional(motivo, "o motivo", 300)
    if not obs:
        raise ErroRegra("Indique o motivo da interrupção.", campo="motivo")
    with bd.transacao():
        n = bd.atualizar("UPDATE execucao SET estado = 'INTERROMPIDA', observacoes = %s "
                         "WHERE id_execucao = %s AND estado = 'EM_CURSO'", (obs, id_execucao))
        if n != 1:
            raise ErroRegra("RN13: este lote já terminou.")
        auditoria.registar(bd, ator["id_utilizador"], "INTERROMPER_LOTE", "EXECUCAO", id_execucao,
                           f"{e['codigo_lote']}: {obs}")


def listar_lotes(bd, q="", estado="", id_maquina=None, de=None, ate=None, apenas_operador=None,
                 pagina=1, por_pagina=15):
    onde, params = ["1 = 1"], []
    if q:
        onde.append("(e.codigo_lote LIKE %s OR r.codigo LIKE %s OR r.nome LIKE %s)")
        params += [like(q)] * 3
    if estado:
        onde.append("e.estado = %s")
        params.append(estado)
    if id_maquina:
        onde.append("a.id_maquina = %s")
        params.append(id_maquina)
    if de:
        onde.append("e.inicio >= %s")
        params.append(de)
    if ate:
        onde.append("e.inicio <= %s")
        params.append(ate)
    if apenas_operador:
        onde.append("e.id_operador = %s")
        params.append(apenas_operador)
    base = ("FROM execucao e JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao "
            "JOIN maquina m ON m.id_maquina = a.id_maquina JOIN versao_receita v ON v.id_versao = a.id_versao "
            "JOIN receita r ON r.id_receita = v.id_receita JOIN utilizador u ON u.id_utilizador = e.id_operador "
            "WHERE " + " AND ".join(onde))
    sql = ("SELECT e.id_execucao, e.codigo_lote, e.estado, e.inicio, e.fim, e.quantidade, e.observacoes, "
           "m.codigo AS maquina, r.codigo AS receita, v.numero_versao, v.id_versao, u.nome AS operador " + base +
           " ORDER BY e.inicio DESC, e.id_execucao DESC")
    if por_pagina is None:
        return bd.todos(sql, params), None
    pag = paginacao(bd.contar("SELECT COUNT(*) AS n " + base, params), pagina, por_pagina)
    return bd.todos(sql + " LIMIT %s OFFSET %s", params + [por_pagina, pag["offset"]]), pag


def rastreabilidade(bd, codigo_lote):
    """UC14: de um lote, a máquina, a versão, quem a aprovou e os valores em vigor."""
    linhas = bd.todos("SELECT * FROM vw_rastreabilidade_lote WHERE codigo_lote = %s ORDER BY parametro", (codigo_lote,))
    if not linhas:
        raise NaoEncontrado("Lote não encontrado.")
    cab = {k: linhas[0][k] for k in ("codigo_lote", "estado_execucao", "inicio", "fim", "quantidade", "observacoes",
                                     "maquina", "receita", "receita_nome", "id_versao", "numero_versao", "operador",
                                     "aprovador", "aprovada_em")}
    params = [l for l in linhas if l["parametro"]]
    return cab, params


def totais(bd):
    """Números do painel."""
    return bd.um(
        "SELECT (SELECT COUNT(*) FROM versao_receita WHERE estado = 'EM_REVISAO') AS pendentes, "
        " (SELECT COUNT(*) FROM versao_receita WHERE estado = 'RASCUNHO') AS rascunhos, "
        " (SELECT COUNT(*) FROM versao_receita WHERE estado = 'APROVADA') AS aprovadas, "
        " (SELECT COUNT(*) FROM execucao WHERE estado = 'EM_CURSO') AS lotes_em_curso, "
        " (SELECT COUNT(*) FROM maquina WHERE estado = 'ATIVA') AS maquinas_ativas, "
        " (SELECT COUNT(*) FROM maquina m WHERE m.estado = 'ATIVA' AND NOT EXISTS (SELECT 1 FROM atribuicao a "
        "    WHERE a.id_maquina = m.id_maquina AND a.data_inicio <= NOW() AND (a.data_fim IS NULL OR a.data_fim > NOW()))) "
        "    AS maquinas_sem_receita, "
        " (SELECT COUNT(*) FROM utilizador WHERE ativo = TRUE) AS utilizadores_ativos, "
        " (SELECT COUNT(*) FROM utilizador WHERE bloqueado_ate IS NOT NULL AND bloqueado_ate > NOW()) AS contas_bloqueadas")
