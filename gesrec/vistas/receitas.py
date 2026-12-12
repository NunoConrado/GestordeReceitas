"""Receitas, versões, aprovação e comparação (UC05 a UC09, UC13)."""
from flask import Blueprint, Response, current_app, flash, g, redirect, render_template, request, url_for

from .. import seguranca
from ..db import obter_bd
from ..erros import ErroLinhas, ErroRegra
from ..servicos import cadastros, exportacao, receitas
from ..util import fmt_num, inteiro_ou

bp = Blueprint("receitas", __name__)


@bp.route("/receitas")
@seguranca.requer("receitas.ver")
def lista():
    itens, pag = receitas.listar_receitas(obter_bd(), request.args.get("q", ""), request.args.get("estado", ""),
                                          inteiro_ou(request.args.get("pagina")), current_app.config["ITENS_POR_PAGINA"])
    return render_template("receitas.html", itens=itens, pag=pag, q=request.args.get("q", ""),
                           estado=request.args.get("estado", ""), estados=receitas.ESTADOS)


@bp.route("/receitas/nova", methods=["GET", "POST"])
@seguranca.requer("receitas.gerir")
def nova():
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            _, id_versao = receitas.criar_receita(obter_bd(), g.utilizador, f.get("codigo"), f.get("nome"),
                                                  f.get("produto"), f.get("descricao"))
        except ErroRegra as e:
            erro = e
        else:
            flash("Receita criada com a versão 1 em rascunho. Acrescente agora os parâmetros.", "ok")
            return redirect(url_for("receitas.versao_editar", id_versao=id_versao))
    return render_template("receita_form.html", r=None, f=f, erro=erro), (422 if erro else 200)


@bp.route("/receitas/<int:id_receita>")
@seguranca.requer("receitas.ver")
def detalhe(id_receita):
    bd = obter_bd()
    r = receitas.obter_receita(bd, id_receita)
    return render_template("receita.html", r=r, versoes=receitas.listar_versoes(bd, id_receita))


@bp.route("/receitas/<int:id_receita>/editar", methods=["GET", "POST"])
@seguranca.requer("receitas.gerir")
def editar(id_receita):
    bd = obter_bd()
    r = receitas.obter_receita(bd, id_receita)
    erro, f = None, {}
    if request.method == "POST":
        f = request.form
        try:
            receitas.editar_receita(bd, g.utilizador, id_receita, f.get("nome"), f.get("produto"),
                                    f.get("descricao"), f.get("ativo") == "1")
        except ErroRegra as e:
            erro = e
        else:
            flash("Alterações guardadas.", "ok")
            return redirect(url_for("receitas.detalhe", id_receita=id_receita))
    return render_template("receita_form.html", r=r, f=f, erro=erro), (422 if erro else 200)


@bp.route("/receitas/<int:id_receita>/versoes", methods=["POST"])
@seguranca.requer("versoes.editar")
def versao_nova(id_receita):
    copiar = request.form.get("copiar_de") or None
    try:
        id_versao, saltados = receitas.criar_versao(obter_bd(), g.utilizador, id_receita,
                                                    int(copiar) if copiar else None)
    except ErroRegra as e:
        flash(e.mensagem, "erro")
        return redirect(url_for("receitas.detalhe", id_receita=id_receita))
    msg = "Nova versão criada em rascunho."
    if saltados:
        msg += f" {saltados} parâmetro(s) desativado(s) não foram copiados."
    flash(msg, "ok")
    return redirect(url_for("receitas.versao_editar", id_versao=id_versao))


@bp.route("/versoes/<int:id_versao>")
@seguranca.requer("receitas.ver")
def versao(id_versao):
    bd = obter_bd()
    v = receitas.obter_versao(bd, id_versao)
    ref = receitas.versao_de_referencia(bd, v)
    outras = [x for x in receitas.listar_versoes(bd, v["id_receita"]) if x["id_versao"] != id_versao]
    return render_template("versao.html", v=v, linhas=receitas.linhas_da_versao(bd, id_versao),
                           maquinas=receitas.maquinas_da_versao(bd, id_versao), ref=ref, outras=outras,
                           estados=receitas.ESTADOS)


def _ler_linhas(form):
    postadas = {}
    for chave in form.keys():
        if chave.startswith("nom_"):
            pid = chave[4:]
            if pid.isdigit():
                postadas[int(pid)] = {"nominal": form.get(f"nom_{pid}", ""), "min": form.get(f"min_{pid}", ""),
                                      "max": form.get(f"max_{pid}", "")}
    nova = {"id_parametro": form.get("novo_parametro", ""), "nominal": form.get("novo_nom", ""),
            "min": form.get("novo_min", ""), "max": form.get("novo_max", "")}
    return postadas, nova


@bp.route("/versoes/<int:id_versao>/editar", methods=["GET", "POST"])
@seguranca.requer("versoes.editar")
def versao_editar(id_versao):
    bd = obter_bd()
    v = receitas.obter_versao(bd, id_versao)
    erros, valores, nova, erro = {}, None, {}, None
    if request.method == "POST":
        postadas, nova = _ler_linhas(request.form)
        remover = [x for x in request.form.getlist("remover") if x.isdigit()]
        try:
            receitas.guardar_versao(bd, g.utilizador, id_versao, postadas, nova if nova["id_parametro"] else None,
                                    remover, request.form.get("notas", ""))
        except ErroLinhas as e:
            erro, erros, valores = e, e.erros, e.valores
        except ErroRegra as e:
            erro = e
        else:
            if request.form.get("destino") == "submeter":
                try:
                    receitas.submeter(bd, g.utilizador, id_versao)
                except ErroRegra as e:
                    flash(e.mensagem, "erro")
                    return redirect(url_for("receitas.versao_editar", id_versao=id_versao))
                flash("Versão submetida para revisão.", "ok")
                return redirect(url_for("receitas.versao", id_versao=id_versao))
            flash("Rascunho guardado.", "ok")
            return redirect(url_for("receitas.versao_editar", id_versao=id_versao))
    if v["estado"] != "RASCUNHO":
        flash("Só as versões em rascunho se alteram (RN02).", "aviso")
        return redirect(url_for("receitas.versao", id_versao=id_versao))
    guardadas = receitas.linhas_da_versao(bd, id_versao)
    if valores is None:
        linhas = [{"id_parametro": l["id_parametro"], "parametro": l["parametro"], "unidade": l["unidade"],
                   "nominal": fmt_num(l["valor_nominal"]), "min": fmt_num(l["valor_min"]),
                   "max": fmt_num(l["valor_max"])} for l in guardadas]
    else:  # voltou com erros: mostra o que o utilizador escreveu
        catalogo = {p["id_parametro"]: p for p in cadastros.listar_parametros(bd, por_pagina=None)[0]}
        linhas = [{"id_parametro": pid, "parametro": catalogo[pid]["nome"], "unidade": catalogo[pid]["unidade"],
                   "nominal": x.get("nominal", ""), "min": x.get("min", ""), "max": x.get("max", "")}
                  for pid, x in sorted(valores.items(), key=lambda kv: catalogo[kv[0]]["nome"].lower())
                  if pid in catalogo]
    usados = {l["id_parametro"] for l in linhas}
    livres = [p for p in cadastros.listar_parametros(bd, por_pagina=None, so_ativos=True)[0] if p["id_parametro"] not in usados]
    catalogo_abs = {p["id_parametro"]: p for p in cadastros.listar_parametros(bd, por_pagina=None)[0]}
    return render_template("versao_editar.html", v=v, linhas=linhas, livres=livres, erros=erros, nova=nova,
                           erro=erro, catalogo=catalogo_abs), (422 if erro else 200)


@bp.route("/versoes/<int:id_versao>/submeter", methods=["POST"])
@seguranca.requer("versoes.submeter")
def versao_submeter(id_versao):
    try:
        receitas.submeter(obter_bd(), g.utilizador, id_versao)
        flash("Versão submetida para revisão.", "ok")
    except ErroRegra as e:
        flash(e.mensagem, "erro")
    return redirect(url_for("receitas.versao", id_versao=id_versao))


@bp.route("/versoes/<int:id_versao>/decidir", methods=["POST"])
@seguranca.requer("versoes.decidir")
def versao_decidir(id_versao):
    aprovar = request.form.get("decisao") == "aprovar"
    try:
        receitas.decidir(obter_bd(), g.utilizador, id_versao, aprovar, request.form.get("comentario", ""))
        flash("Versão aprovada." if aprovar else "Versão rejeitada.", "ok")
    except ErroRegra as e:
        flash(e.mensagem, "erro")
    return redirect(url_for("receitas.versao", id_versao=id_versao))


@bp.route("/versoes/<int:id_versao>/obsoletar", methods=["POST"])
@seguranca.requer("versoes.obsoletar")
def versao_obsoletar(id_versao):
    try:
        receitas.obsoletar(obter_bd(), g.utilizador, id_versao, request.form.get("motivo", ""))
        flash("Versão obsoleta. As atribuições em aberto terminaram.", "ok")
    except ErroRegra as e:
        flash(e.mensagem, "erro")
    return redirect(url_for("receitas.versao", id_versao=id_versao))


@bp.route("/aprovacoes")
@seguranca.requer("versoes.decidir")
def aprovacoes():
    return render_template("aprovacoes.html", itens=receitas.listar_pendentes(obter_bd()))


@bp.route("/comparar")
@seguranca.requer("versoes.comparar")
def comparar():
    bd = obter_bd()
    a, b = request.args.get("a", type=int), request.args.get("b", type=int)
    if not a or not b:
        flash("Escolha duas versões para comparar.", "aviso")
        return redirect(url_for("receitas.lista"))
    try:
        va, vb, linhas, resumo = receitas.comparar(bd, a, b)
    except ErroRegra as e:
        flash(e.mensagem, "erro")
        return redirect(url_for("receitas.lista"))
    return render_template("comparar.html", a=va, b=vb, linhas=linhas, resumo=resumo)


# ----------------------------------------------------------------- exportações

@bp.route("/versoes/<int:id_versao>/exportar.csv")
@seguranca.requer("receitas.ver")
def versao_csv(id_versao):
    bd = obter_bd()
    v = receitas.obter_versao(bd, id_versao)
    dados = exportacao.csv_versao(v, receitas.linhas_da_versao(bd, id_versao))
    nome = f"receita-{v['receita_codigo']}-v{v['numero_versao']}.csv"
    return Response(dados, mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@bp.route("/versoes/<int:id_versao>/ficha.pdf")
@seguranca.requer("receitas.ver")
def versao_pdf(id_versao):
    bd = obter_bd()
    v = receitas.obter_versao(bd, id_versao)
    dados = exportacao.pdf_ficha_versao(v, receitas.linhas_da_versao(bd, id_versao),
                                        receitas.maquinas_da_versao(bd, id_versao), g.utilizador["nome"])
    nome = f"ficha-{v['receita_codigo']}-v{v['numero_versao']}.pdf"
    return Response(dados, mimetype="application/pdf", headers={"Content-Disposition": f'inline; filename="{nome}"'})


@bp.route("/versoes/<int:id_versao>/enviar-maquina", methods=["POST"])
@seguranca.requer("receitas.gerir")
def versao_enviar(id_versao):
    """RI13: simulação do envio da receita à máquina. Mostra o conteúdo da mensagem; não há ligação real."""
    bd = obter_bd()
    v = receitas.obter_versao(bd, id_versao)
    maquinas = receitas.maquinas_da_versao(bd, id_versao)
    if v["estado"] != "APROVADA" or not maquinas:
        flash("Só se enviam versões aprovadas que estejam atribuídas a uma máquina.", "erro")
        return redirect(url_for("receitas.versao", id_versao=id_versao))
    import json
    mensagens = [exportacao.payload_maquina(v, receitas.linhas_da_versao(bd, id_versao), m["codigo"]) for m in maquinas]
    flash("Envio simulado: " + ", ".join(m["codigo"] for m in maquinas) + ". Não há ligação a máquinas reais.", "ok")
    return render_template("envio.html", v=v, mensagens=[json.dumps(m, ensure_ascii=False, indent=2) for m in mensagens])
