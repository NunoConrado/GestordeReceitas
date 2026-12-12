"""Receitas e versões: criar, editar, submeter, decidir, obsoletar e comparar (UC05 a UC09, UC13)."""
from decimal import Decimal

from ..erros import ErroLinhas, ErroRegra, NaoEncontrado
from ..util import (codigo_valido, fmt_num, like, paginacao, parse_decimal, texto_obrigatorio,
                    texto_opcional)
from . import auditoria

ESTADOS = {
    "RASCUNHO": "Rascunho",
    "EM_REVISAO": "Em revisão",
    "APROVADA": "Aprovada",
    "REJEITADA": "Rejeitada",
    "OBSOLETA": "Obsoleta",
}


# -------------------------------------------------------------------- receitas

def listar_receitas(bd, q="", estado="", pagina=1, por_pagina=15):
    onde, params = ["1 = 1"], []
    if q:
        onde.append("(r.codigo LIKE %s OR r.nome LIKE %s OR r.produto LIKE %s)")
        params += [like(q)] * 3
    if estado:
        onde.append("EXISTS (SELECT 1 FROM versao_receita v WHERE v.id_receita = r.id_receita AND v.estado = %s)")
        params.append(estado)
    cond = " AND ".join(onde)
    pag = paginacao(bd.contar("SELECT COUNT(*) AS n FROM receita r WHERE " + cond, params), pagina, por_pagina)
    itens = bd.todos(
        "SELECT r.*, "
        " (SELECT COUNT(*) FROM versao_receita v WHERE v.id_receita = r.id_receita) AS n_versoes, "
        " (SELECT v.numero_versao FROM versao_receita v WHERE v.id_receita = r.id_receita "
        "   ORDER BY v.numero_versao DESC LIMIT 1) AS ultima, "
        " (SELECT v.estado FROM versao_receita v WHERE v.id_receita = r.id_receita "
        "   ORDER BY v.numero_versao DESC LIMIT 1) AS estado_ultima, "
        " (SELECT v.id_versao FROM versao_receita v WHERE v.id_receita = r.id_receita "
        "   ORDER BY v.numero_versao DESC LIMIT 1) AS id_ultima, "
        " (SELECT COUNT(*) FROM versao_receita v WHERE v.id_receita = r.id_receita AND v.estado = 'APROVADA') AS n_aprovadas "
        "FROM receita r WHERE " + cond + " ORDER BY r.codigo LIMIT %s OFFSET %s",
        params + [por_pagina, pag["offset"]])
    return itens, pag


def obter_receita(bd, id_receita):
    r = bd.um("SELECT * FROM receita WHERE id_receita = %s", (id_receita,))
    if not r:
        raise NaoEncontrado("Receita não encontrada.")
    return r


def _validar_receita(nome, produto, descricao):
    return (texto_obrigatorio(nome, "o nome", 100, minimo=3), texto_obrigatorio(produto, "o produto", 100),
            texto_opcional(descricao, "a descrição", 300))


def criar_receita(bd, ator, codigo, nome, produto, descricao):
    """Cria a receita e a sua primeira versão, em rascunho, numa só transação."""
    codigo = codigo_valido(codigo, "código", 20)
    nome, produto, descricao = _validar_receita(nome, produto, descricao)
    with bd.transacao():
        id_receita = bd.exec("INSERT INTO receita (codigo, nome, produto, descricao) VALUES (%s, %s, %s, %s)",
                             (codigo, nome, produto, descricao))
        id_versao = bd.exec("INSERT INTO versao_receita (id_receita, numero_versao, id_criador) VALUES (%s, 0, %s)",
                            (id_receita, ator["id_utilizador"]))
        auditoria.registar(bd, ator["id_utilizador"], "CRIAR", "RECEITA", id_receita, codigo)
        auditoria.registar(bd, ator["id_utilizador"], "CRIAR_VERSAO", "VERSAO", id_versao, f"{codigo} versão 1")
    return id_receita, id_versao


def editar_receita(bd, ator, id_receita, nome, produto, descricao, ativo):
    antes = obter_receita(bd, id_receita)
    nome, produto, descricao = _validar_receita(nome, produto, descricao)
    if antes["ativo"] and not ativo:
        em_uso = bd.contar("SELECT COUNT(*) AS n FROM atribuicao a JOIN versao_receita v ON v.id_versao = a.id_versao "
                           "WHERE v.id_receita = %s AND (a.data_fim IS NULL OR a.data_fim > NOW())", (id_receita,))
        if em_uso:
            raise ErroRegra("RN16: a receita está atribuída a máquinas. Obsolete as versões em uso antes de a desativar.")
    with bd.transacao():
        bd.exec("UPDATE receita SET nome = %s, produto = %s, descricao = %s, ativo = %s WHERE id_receita = %s",
                (nome, produto, descricao, bool(ativo), id_receita))
        auditoria.registar(bd, ator["id_utilizador"], "EDITAR", "RECEITA", id_receita, antes["codigo"])
        if bool(ativo) != bool(antes["ativo"]):
            auditoria.registar(bd, ator["id_utilizador"], "ATIVAR" if ativo else "DESATIVAR", "RECEITA",
                               id_receita, antes["codigo"])


# --------------------------------------------------------------------- versões

_SQL_VERSAO = (
    "SELECT v.*, r.codigo AS receita_codigo, r.nome AS receita_nome, r.produto, r.ativo AS receita_ativa, "
    " uc.nome AS criador, ua.nome AS aprovador, "
    " (SELECT COUNT(*) FROM versao_parametro vp WHERE vp.id_versao = v.id_versao) AS n_parametros "
    "FROM versao_receita v JOIN receita r ON r.id_receita = v.id_receita "
    "JOIN utilizador uc ON uc.id_utilizador = v.id_criador "
    "LEFT JOIN utilizador ua ON ua.id_utilizador = v.id_aprovador ")


def obter_versao(bd, id_versao):
    v = bd.um(_SQL_VERSAO + "WHERE v.id_versao = %s", (id_versao,))
    if not v:
        raise NaoEncontrado("Versão não encontrada.")
    return v


def listar_versoes(bd, id_receita):
    return bd.todos(_SQL_VERSAO + "WHERE v.id_receita = %s ORDER BY v.numero_versao DESC", (id_receita,))


def linhas_da_versao(bd, id_versao):
    return bd.todos("SELECT id_parametro, parametro, unidade, valor_nominal, valor_min, valor_max "
                    "FROM vw_parametros_versao WHERE id_versao = %s ORDER BY parametro", (id_versao,))


def maquinas_da_versao(bd, id_versao):
    """Máquinas onde a versão vigora neste momento."""
    return bd.todos("SELECT m.id_maquina, m.codigo, a.id_atribuicao, a.data_inicio "
                    "FROM atribuicao a JOIN maquina m ON m.id_maquina = a.id_maquina "
                    "WHERE a.id_versao = %s AND a.data_inicio <= NOW() AND (a.data_fim IS NULL OR a.data_fim > NOW()) "
                    "ORDER BY m.codigo", (id_versao,))


def criar_versao(bd, ator, id_receita, copiar_de=None):
    """Nova versão em rascunho, com o número seguinte. Pode copiar os valores de uma versão anterior (RF10)."""
    receita = obter_receita(bd, id_receita)
    if not receita["ativo"]:
        raise ErroRegra("RN16: a receita está desativada, por isso não aceita versões novas.")
    saltados = 0
    with bd.transacao():
        id_versao = bd.exec("INSERT INTO versao_receita (id_receita, numero_versao, id_criador) VALUES (%s, 0, %s)",
                            (id_receita, ator["id_utilizador"]))
        nova = bd.um("SELECT numero_versao FROM versao_receita WHERE id_versao = %s", (id_versao,))
        detalhe = f"{receita['codigo']} versão {nova['numero_versao']}"
        if copiar_de:
            origem = bd.um("SELECT id_versao, numero_versao FROM versao_receita WHERE id_versao = %s AND id_receita = %s",
                           (copiar_de, id_receita))
            if not origem:
                raise ErroRegra("A versão escolhida para copiar não pertence a esta receita.")
            total = bd.contar("SELECT COUNT(*) AS n FROM versao_parametro WHERE id_versao = %s", (origem["id_versao"],))
            copiados = bd.atualizar(
                "INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) "
                "SELECT %s, vp.id_parametro, vp.valor_nominal, vp.valor_min, vp.valor_max "
                "FROM versao_parametro vp JOIN parametro p ON p.id_parametro = vp.id_parametro "
                "WHERE vp.id_versao = %s AND p.ativo = TRUE", (id_versao, origem["id_versao"]))
            saltados = total - copiados
            detalhe += f", copiada da versão {origem['numero_versao']}"
        auditoria.registar(bd, ator["id_utilizador"], "CRIAR_VERSAO", "VERSAO", id_versao, detalhe)
    return id_versao, saltados


def _validar_linha(parametro, nominal, minimo, maximo):
    """Valida uma linha do editor. Devolve (nominal, mínimo, máximo) ou levanta ErroRegra."""
    nom = parse_decimal(nominal, "valor nominal")
    mn = parse_decimal(minimo, "valor mínimo")
    mx = parse_decimal(maximo, "valor máximo")
    if not (mn <= nom <= mx):
        raise ErroRegra("RN07: tem de ser mínimo ≤ nominal ≤ máximo.")
    lo, hi = parametro["limite_abs_min"], parametro["limite_abs_max"]
    if lo is not None and mn < lo:
        raise ErroRegra(f"RN07: o mínimo não pode ser inferior a {fmt_num(lo)} {parametro['unidade']} (limite absoluto).")
    if hi is not None and mx > hi:
        raise ErroRegra(f"RN07: o máximo não pode ser superior a {fmt_num(hi)} {parametro['unidade']} (limite absoluto).")
    return nom, mn, mx


def guardar_versao(bd, ator, id_versao, postadas, nova=None, remover=(), notas=""):
    """Guarda o rascunho de uma só vez (RF08, RF09, RF11): atualiza as linhas, acrescenta a nova, retira as marcadas.

    postadas: {id_parametro: {"nominal": str, "min": str, "max": str}}; nova: {"id_parametro", "nominal", "min", "max"}.
    """
    v = obter_versao(bd, id_versao)
    if v["estado"] != "RASCUNHO":
        raise ErroRegra("RN02: só as versões em rascunho se alteram.")
    notas = texto_opcional(notas, "as notas", 300)
    remover = {int(x) for x in remover}
    finais = {int(pid): dict(valores) for pid, valores in postadas.items() if int(pid) not in remover}
    if nova and nova.get("id_parametro"):
        pid = int(nova["id_parametro"])
        if pid in finais:
            raise ErroRegra("RN08: este parâmetro já está na versão.")
        finais[pid] = {"nominal": nova.get("nominal", ""), "min": nova.get("min", ""), "max": nova.get("max", "")}
    catalogo = {p["id_parametro"]: p for p in bd.todos("SELECT * FROM parametro")}
    erros, convertidos = {}, {}
    for pid, valores in finais.items():
        if pid not in catalogo:
            erros[pid] = "Parâmetro desconhecido."
            continue
        try:
            convertidos[pid] = _validar_linha(catalogo[pid], valores.get("nominal"), valores.get("min"), valores.get("max"))
        except ErroRegra as e:
            erros[pid] = e.mensagem
    if erros:
        raise ErroLinhas(erros, finais)
    with bd.transacao():
        atual = bd.um("SELECT estado FROM versao_receita WHERE id_versao = %s FOR UPDATE", (id_versao,))
        if atual["estado"] != "RASCUNHO":
            raise ErroRegra("RN02: só as versões em rascunho se alteram.")
        existentes = {r["id_parametro"] for r in bd.todos(
            "SELECT id_parametro FROM versao_parametro WHERE id_versao = %s", (id_versao,))}
        for pid in existentes - set(convertidos):
            bd.exec("DELETE FROM versao_parametro WHERE id_versao = %s AND id_parametro = %s", (id_versao, pid))
        for pid, (nom, mn, mx) in convertidos.items():
            if pid in existentes:
                bd.exec("UPDATE versao_parametro SET valor_nominal = %s, valor_min = %s, valor_max = %s "
                        "WHERE id_versao = %s AND id_parametro = %s", (nom, mn, mx, id_versao, pid))
            else:
                bd.exec("INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) "
                        "VALUES (%s, %s, %s, %s, %s)", (id_versao, pid, nom, mn, mx))
        bd.exec("UPDATE versao_receita SET notas = %s WHERE id_versao = %s", (notas, id_versao))
        auditoria.registar(bd, ator["id_utilizador"], "EDITAR_VERSAO", "VERSAO", id_versao,
                           f"{v['receita_codigo']} versão {v['numero_versao']}: {len(convertidos)} parâmetros")


def _transitar(bd, id_versao, de, sql_set, params, mensagem):
    """UPDATE condicionado ao estado de partida. Se ninguém mudou nada, devolve 0 linhas."""
    n = bd.atualizar(f"UPDATE versao_receita SET {sql_set} WHERE id_versao = %s AND estado = %s",
                     tuple(params) + (id_versao, de))
    if n != 1:
        raise ErroRegra(mensagem)


def submeter(bd, ator, id_versao):
    """RF12: do rascunho para a revisão. A base de dados exige pelo menos um parâmetro (RN06)."""
    v = obter_versao(bd, id_versao)
    with bd.transacao():
        _transitar(bd, id_versao, "RASCUNHO", "estado = 'EM_REVISAO'", (),
                   "RN01: só se submetem versões em rascunho.")
        auditoria.registar(bd, ator["id_utilizador"], "SUBMETER", "VERSAO", id_versao,
                           f"{v['receita_codigo']} versão {v['numero_versao']}")


def decidir(bd, ator, id_versao, aprovar, comentario=""):
    """RF13 e RF14: aprovar ou rejeitar. Quem criou a versão não a pode decidir (RN04)."""
    v = obter_versao(bd, id_versao)
    comentario = texto_opcional(comentario, "o comentário", 300)
    if v["id_criador"] == ator["id_utilizador"]:
        raise ErroRegra("RN04: quem cria uma versão não a pode aprovar nem rejeitar.")
    if not aprovar and not comentario:
        raise ErroRegra("RN05: a rejeição precisa de um comentário.", campo="comentario")
    novo = "APROVADA" if aprovar else "REJEITADA"
    with bd.transacao():
        _transitar(bd, id_versao, "EM_REVISAO", "estado = %s, id_aprovador = %s, comentario_decisao = %s",
                   (novo, ator["id_utilizador"], comentario),
                   "RN01: só se decidem versões em revisão.")
        auditoria.registar(bd, ator["id_utilizador"], "APROVAR" if aprovar else "REJEITAR", "VERSAO", id_versao,
                           f"{v['receita_codigo']} versão {v['numero_versao']}" + (f": {comentario}" if comentario else ""))


def obsoletar(bd, ator, id_versao, motivo):
    """RF15: retira a versão de uso. As atribuições em aberto terminam (RN11)."""
    v = obter_versao(bd, id_versao)
    motivo = texto_opcional(motivo, "o motivo", 300)
    if not motivo:
        raise ErroRegra("RN05: indique o motivo da obsolescência.", campo="motivo")
    em_curso = bd.contar("SELECT COUNT(*) AS n FROM execucao e JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao "
                         "WHERE a.id_versao = %s AND e.estado = 'EM_CURSO'", (id_versao,))
    if em_curso:
        raise ErroRegra("Há um lote em curso com esta versão. Termine o lote antes de a obsoletar.")
    with bd.transacao():
        _transitar(bd, id_versao, "APROVADA", "estado = 'OBSOLETA', motivo_obsolescencia = %s", (motivo,),
                   "RN01: só se obsoletam versões aprovadas.")
        auditoria.registar(bd, ator["id_utilizador"], "OBSOLETAR", "VERSAO", id_versao,
                           f"{v['receita_codigo']} versão {v['numero_versao']}: {motivo}")


def listar_pendentes(bd):
    """Versões à espera de decisão, da mais antiga para a mais recente (RF16)."""
    return bd.todos(_SQL_VERSAO + "WHERE v.estado = 'EM_REVISAO' ORDER BY v.submetida_em, v.id_versao")


def versao_de_referencia(bd, v):
    """A versão com que vale a pena comparar: a aprovada mais recente da receita, ou a anterior."""
    ref = bd.um("SELECT id_versao, numero_versao, estado FROM versao_receita WHERE id_receita = %s AND id_versao <> %s "
                "AND estado = 'APROVADA' ORDER BY numero_versao DESC LIMIT 1", (v["id_receita"], v["id_versao"]))
    if ref:
        return ref
    return bd.um("SELECT id_versao, numero_versao, estado FROM versao_receita WHERE id_receita = %s AND "
                 "numero_versao < %s ORDER BY numero_versao DESC LIMIT 1", (v["id_receita"], v["numero_versao"]))


# ------------------------------------------------------------------- comparação

def comparar(bd, id_a, id_b):
    """RF17: parâmetro a parâmetro, o que mudou entre duas versões da mesma receita (igual, alterado,
    acrescentado ou removido)."""
    a, b = obter_versao(bd, id_a), obter_versao(bd, id_b)
    if a["id_receita"] != b["id_receita"]:
        raise ErroRegra("Só se comparam versões da mesma receita.")
    la = {x["id_parametro"]: x for x in linhas_da_versao(bd, id_a)}
    lb = {x["id_parametro"]: x for x in linhas_da_versao(bd, id_b)}
    nomes = {**{k: x["parametro"] for k, x in la.items()}, **{k: x["parametro"] for k, x in lb.items()}}
    linhas = []
    for pid in sorted(nomes, key=lambda k: nomes[k].lower()):
        x, y = la.get(pid), lb.get(pid)
        if x and y:
            igual = (x["valor_nominal"], x["valor_min"], x["valor_max"]) == (y["valor_nominal"], y["valor_min"], y["valor_max"])
            estado = "igual" if igual else "alterado"
        else:
            estado = "removido" if x else "acrescentado"
        linhas.append({"parametro": nomes[pid], "unidade": (x or y)["unidade"], "estado": estado, "a": x, "b": y})
    resumo = {k: sum(1 for l in linhas if l["estado"] == k) for k in ("igual", "alterado", "acrescentado", "removido")}
    return a, b, linhas, resumo


def posicao_na_faixa(valor, minimo, maximo):
    """Posição (0 a 100) de um valor entre o mínimo e o máximo, para desenhar a faixa de tolerância."""
    if maximo == minimo:
        return 50.0
    return float((Decimal(valor) - Decimal(minimo)) / (Decimal(maximo) - Decimal(minimo)) * 100)
