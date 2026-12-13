"""Painel inicial e consulta da auditoria (UC14)."""
from flask import Blueprint, Response, current_app, flash, g, render_template, request

from .. import seguranca
from ..db import obter_bd
from ..erros import ErroRegra
from ..servicos import auditoria, exportacao, producao, receitas
from ..util import inteiro_ou, parse_data

bp = Blueprint("consultas", __name__)


@bp.route("/")
@seguranca.requer_login
def painel():
    bd, u = obter_bd(), g.utilizador
    ctx = {"totais": producao.totais(bd)}
    if u["perfil"] == "OPERADOR":
        ctx["maquinas"] = producao.maquinas_do_operador(bd)
        ctx["meus_lotes"] = producao.listar_lotes(bd, apenas_operador=u["id_utilizador"], por_pagina=5, pagina=1)[0]
    elif u["perfil"] == "TECNICO":
        ctx["rascunhos"] = bd.todos("SELECT v.id_versao, v.numero_versao, r.codigo, r.nome, v.criada_em "
                                    "FROM versao_receita v JOIN receita r ON r.id_receita = v.id_receita "
                                    "WHERE v.estado = 'RASCUNHO' ORDER BY v.criada_em DESC LIMIT 6")
        ctx["rejeitadas"] = bd.todos("SELECT v.id_versao, v.numero_versao, r.codigo, v.comentario_decisao, v.decidida_em "
                                     "FROM versao_receita v JOIN receita r ON r.id_receita = v.id_receita "
                                     "WHERE v.estado = 'REJEITADA' ORDER BY v.decidida_em DESC LIMIT 4")
        ctx["sem_receita"] = bd.todos("SELECT m.id_maquina, m.codigo, m.designacao FROM maquina m "
                                      "WHERE m.estado = 'ATIVA' AND NOT EXISTS (SELECT 1 FROM atribuicao a "
                                      "WHERE a.id_maquina = m.id_maquina AND a.data_inicio <= NOW() "
                                      "AND (a.data_fim IS NULL OR a.data_fim > NOW())) ORDER BY m.codigo")
    elif u["perfil"] == "APROVADOR":
        ctx["pendentes"] = receitas.listar_pendentes(bd)
        ctx["recentes"] = auditoria.recentes(bd, 6)
    else:
        ctx["recentes"] = auditoria.recentes(bd, 8)
    return render_template("painel.html", **ctx)


def _periodo():
    try:
        return parse_data(request.args.get("de")), parse_data(request.args.get("ate"), fim_do_dia=True)
    except ErroRegra as e:
        flash(e.mensagem, "erro")
        return None, None


@bp.route("/auditoria")
@seguranca.requer("auditoria")
def auditoria_lista():
    de, ate = _periodo()
    itens, pag = auditoria.listar(obter_bd(), request.args.get("utilizador", ""), request.args.get("entidade", ""),
                                  request.args.get("acao", ""), de, ate, inteiro_ou(request.args.get("pagina")), 20)
    return render_template("auditoria.html", itens=itens, pag=pag, entidades=auditoria.ENTIDADES, acoes=auditoria.ACOES,
                           f={k: request.args.get(k, "") for k in ("utilizador", "entidade", "acao", "de", "ate")})


@bp.route("/auditoria/exportar.csv")
@seguranca.requer("auditoria")
def auditoria_csv():
    de, ate = _periodo()
    itens, _ = auditoria.listar(obter_bd(), request.args.get("utilizador", ""), request.args.get("entidade", ""),
                                request.args.get("acao", ""), de, ate, por_pagina=None)
    return Response(exportacao.csv_auditoria(itens), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="auditoria.csv"'})
