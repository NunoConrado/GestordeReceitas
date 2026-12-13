"""Dados mestre: máquinas (UC03) e catálogo de parâmetros (UC04)."""
from decimal import Decimal

from ..erros import ErroRegra, NaoEncontrado
from ..util import codigo_valido, like, paginacao, parse_decimal, texto_obrigatorio, texto_opcional
from . import auditoria

ESTADOS_MAQUINA = {"ATIVA": "Ativa", "EM_MANUTENCAO": "Em manutenção", "INATIVA": "Inativa"}


# ------------------------------------------------------------------- máquinas

def listar_maquinas(bd, q="", estado="", pagina=1, por_pagina=15):
    onde, params = ["1 = 1"], []
    if q:
        onde.append("(m.codigo LIKE %s OR m.designacao LIKE %s OR m.tipo LIKE %s)")
        params += [like(q)] * 3
    if estado:
        onde.append("m.estado = %s")
        params.append(estado)
    cond = " AND ".join(onde)
    pag = paginacao(bd.contar("SELECT COUNT(*) AS n FROM maquina m WHERE " + cond, params), pagina, por_pagina)
    itens = bd.todos(
        "SELECT m.*, (SELECT COUNT(*) FROM atribuicao a WHERE a.id_maquina = m.id_maquina "
        "AND a.data_inicio <= NOW() AND (a.data_fim IS NULL OR a.data_fim > NOW())) AS vigentes "
        "FROM maquina m WHERE " + cond + " ORDER BY m.codigo LIMIT %s OFFSET %s",
        params + [por_pagina, pag["offset"]])
    return itens, pag


def obter_maquina(bd, id_maquina):
    m = bd.um("SELECT * FROM maquina WHERE id_maquina = %s", (id_maquina,))
    if not m:
        raise NaoEncontrado("Máquina não encontrada.")
    return m


def _validar_maquina(codigo, designacao, tipo, localizacao, estado):
    if estado not in ESTADOS_MAQUINA:
        raise ErroRegra("Escolha o estado da máquina.", campo="estado")
    return (codigo_valido(codigo, "código", 20), texto_obrigatorio(designacao, "a designação", 100),
            texto_obrigatorio(tipo, "o tipo", 50), texto_opcional(localizacao, "a localização", 80), estado)


def criar_maquina(bd, ator, codigo, designacao, tipo, localizacao, estado="ATIVA"):
    dados = _validar_maquina(codigo, designacao, tipo, localizacao, estado)
    with bd.transacao():
        novo = bd.exec("INSERT INTO maquina (codigo, designacao, tipo, localizacao, estado) "
                       "VALUES (%s, %s, %s, %s, %s)", dados)
        auditoria.registar(bd, ator["id_utilizador"], "CRIAR", "MAQUINA", novo, dados[0])
    return novo


def editar_maquina(bd, ator, id_maquina, codigo, designacao, tipo, localizacao, estado):
    antes = obter_maquina(bd, id_maquina)
    dados = _validar_maquina(codigo, designacao, tipo, localizacao, estado)
    with bd.transacao():
        bd.exec("UPDATE maquina SET codigo=%s, designacao=%s, tipo=%s, localizacao=%s, estado=%s "
                "WHERE id_maquina=%s", dados + (id_maquina,))
        auditoria.registar(bd, ator["id_utilizador"], "EDITAR", "MAQUINA", id_maquina,
                           f"{dados[0]}: estado {antes['estado']} para {estado}" if antes["estado"] != estado else dados[0])


# ----------------------------------------------------------------- parâmetros

def listar_parametros(bd, q="", pagina=1, por_pagina=15, so_ativos=False):
    onde, params = ["1 = 1"], []
    if q:
        onde.append("(nome LIKE %s OR unidade LIKE %s)")
        params += [like(q)] * 2
    if so_ativos:
        onde.append("ativo = TRUE")
    cond = " AND ".join(onde)
    if por_pagina is None:
        return bd.todos("SELECT * FROM parametro WHERE " + cond + " ORDER BY nome", params), None
    pag = paginacao(bd.contar("SELECT COUNT(*) AS n FROM parametro WHERE " + cond, params), pagina, por_pagina)
    itens = bd.todos("SELECT p.*, (SELECT COUNT(*) FROM versao_parametro vp WHERE vp.id_parametro = p.id_parametro) AS usos "
                     "FROM parametro p WHERE " + cond.replace("nome", "p.nome").replace("unidade", "p.unidade").replace("ativo", "p.ativo")
                     + " ORDER BY p.nome LIMIT %s OFFSET %s", params + [por_pagina, pag["offset"]])
    return itens, pag


def obter_parametro(bd, id_parametro):
    p = bd.um("SELECT * FROM parametro WHERE id_parametro = %s", (id_parametro,))
    if not p:
        raise NaoEncontrado("Parâmetro não encontrado.")
    return p


def _validar_parametro(nome, unidade, abs_min, abs_max):
    nome = texto_obrigatorio(nome, "o nome", 60)
    unidade = texto_obrigatorio(unidade, "a unidade", 15)
    mn = parse_decimal(abs_min, "limite absoluto mínimo") if (abs_min or "").strip() else None
    mx = parse_decimal(abs_max, "limite absoluto máximo") if (abs_max or "").strip() else None
    if mn is not None and mx is not None and mn > mx:
        raise ErroRegra("O limite absoluto mínimo não pode ser maior do que o máximo.", campo="limite_abs_min")
    return nome, unidade, mn, mx


def criar_parametro(bd, ator, nome, unidade, abs_min, abs_max):
    dados = _validar_parametro(nome, unidade, abs_min, abs_max)
    with bd.transacao():
        novo = bd.exec("INSERT INTO parametro (nome, unidade, limite_abs_min, limite_abs_max) "
                       "VALUES (%s, %s, %s, %s)", dados)
        auditoria.registar(bd, ator["id_utilizador"], "CRIAR", "PARAMETRO", novo, dados[0])
    return novo


def editar_parametro(bd, ator, id_parametro, nome, unidade, abs_min, abs_max, ativo):
    antes = obter_parametro(bd, id_parametro)
    dados = _validar_parametro(nome, unidade, abs_min, abs_max)
    with bd.transacao():
        bd.exec("UPDATE parametro SET nome=%s, unidade=%s, limite_abs_min=%s, limite_abs_max=%s, ativo=%s "
                "WHERE id_parametro=%s", dados + (bool(ativo), id_parametro))
        auditoria.registar(bd, ator["id_utilizador"], "EDITAR", "PARAMETRO", id_parametro, dados[0])
        if bool(ativo) != bool(antes["ativo"]):
            auditoria.registar(bd, ator["id_utilizador"], "ATIVAR" if ativo else "DESATIVAR", "PARAMETRO",
                               id_parametro, dados[0])
