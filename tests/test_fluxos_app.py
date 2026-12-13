"""Testes funcionais da aplicação: o ciclo de vida de uma receita, as regras de negócio vistas pela
interface, os dados mestre e as exportações. Cada ecrã é usado como o utilizador o usaria (pedidos HTTP)."""
import re
import shutil
import subprocess

import pytest

CILINDRO = ("220", "225", "230")  # mínimo, nominal, máximo
CICLO = ("35", "38", "41")


# ------------------------------------------------------------------ ajudantes

def pid(db, nome):
    return db.um("SELECT id_parametro AS i FROM parametro WHERE nome = %s", (nome,))["i"]


def idm(db, codigo):
    return db.um("SELECT id_maquina AS i FROM maquina WHERE codigo = %s", (codigo,))["i"]


def linhas_form(linhas):
    d = {}
    for p, (mn, nom, mx) in linhas.items():
        d[f"min_{p}"], d[f"nom_{p}"], d[f"max_{p}"] = mn, nom, mx
    return d


def guardar(cli, id_versao, linhas, notas="", **extra):
    d = linhas_form(linhas)
    d["notas"] = notas
    d.update(extra)
    return cli.post(f"/versoes/{id_versao}/editar", d)


def estado_versao(db, id_versao):
    return db.um("SELECT estado FROM versao_receita WHERE id_versao = %s", (id_versao,))["estado"]


def nova_receita(tec, db, codigo, linhas=None):
    """Cria a receita (a versão 1 nasce em rascunho) e, se for pedido, guarda os parâmetros."""
    r = tec.post("/receitas/nova", {"codigo": codigo, "nome": f"Receita de teste {codigo}", "produto": "Peça de teste"})
    assert r.status_code == 302, r.get_data(as_text=True)[:400]
    id_versao = int(re.search(r"/versoes/(\d+)/editar", r.headers["Location"]).group(1))
    if linhas:
        assert guardar(tec, id_versao, linhas).status_code == 302
    return id_versao


def aprovada(entrar, db, codigo, linhas=None):
    """Receita com uma versão aprovada, pronta a atribuir."""
    tec, apr = entrar("rmoreira"), entrar("cpinto")
    linhas = linhas or {pid(db, "Temperatura do cilindro"): CILINDRO, pid(db, "Tempo de ciclo"): CICLO}
    id_versao = nova_receita(tec, db, codigo, linhas)
    assert tec.post(f"/versoes/{id_versao}/submeter").status_code == 302
    assert apr.post(f"/versoes/{id_versao}/decidir", {"decisao": "aprovar"}).status_code == 302
    assert estado_versao(db, id_versao) == "APROVADA"
    return id_versao


def nova_maquina(adm, db, codigo, estado="ATIVA"):
    r = adm.post("/maquinas/nova", {"codigo": codigo, "designacao": f"Máquina {codigo}", "tipo": "Teste", "estado": estado})
    assert r.status_code == 302, r.get_data(as_text=True)[:300]
    return idm(db, codigo)


def pagina(r):
    return r.get_data(as_text=True)


def segue(cli, r):
    """Segue o redireccionamento para ler a mensagem que a aplicação mostra."""
    assert r.status_code == 302
    return pagina(cli.get(r.headers["Location"]))


# ------------------------------------------------- o ciclo de vida completo

def test_ciclo_completo_da_receita_ao_lote(entrar, db_app):
    adm, tec, apr, op = entrar("admin"), entrar("rmoreira"), entrar("cpinto"), entrar("tcosta")
    maq = nova_maquina(adm, db_app, "FLX-01")
    cil, ciclo = pid(db_app, "Temperatura do cilindro"), pid(db_app, "Tempo de ciclo")

    id_versao = nova_receita(tec, db_app, "REC-FLX", {cil: CILINDRO, ciclo: CICLO})
    v = db_app.um("SELECT * FROM versao_receita WHERE id_versao = %s", (id_versao,))
    assert (v["numero_versao"], v["estado"]) == (1, "RASCUNHO")

    # o técnico não pode decidir; submete, e depois já não consegue alterar a versão (RN02)
    assert tec.post(f"/versoes/{id_versao}/decidir", {"decisao": "aprovar"}).status_code == 403
    assert tec.post(f"/versoes/{id_versao}/submeter").status_code == 302
    assert estado_versao(db_app, id_versao) == "EM_REVISAO"
    antes = db_app.um("SELECT valor_nominal FROM versao_parametro WHERE id_versao = %s AND id_parametro = %s", (id_versao, cil))
    r = guardar(tec, id_versao, {cil: ("100", "200", "300")})
    assert r.status_code == 302
    assert db_app.um("SELECT valor_nominal FROM versao_parametro WHERE id_versao = %s AND id_parametro = %s", (id_versao, cil)) == antes

    # o aprovador decide, e a decisão só se toma uma vez (RN01)
    assert apr.post(f"/versoes/{id_versao}/decidir", {"decisao": "aprovar", "comentario": "Valores de acordo com a ficha."}).status_code == 302
    v = db_app.um("SELECT v.estado, v.decidida_em, u.username FROM versao_receita v JOIN utilizador u ON u.id_utilizador = v.id_aprovador WHERE id_versao = %s", (id_versao,))
    assert v["estado"] == "APROVADA" and v["username"] == "cpinto" and v["decidida_em"] is not None
    assert "RN01" in segue(apr, apr.post(f"/versoes/{id_versao}/decidir", {"decisao": "rejeitar", "comentario": "tarde demais"}))

    # atribuição à máquina e execução do lote pelo operador
    assert tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": id_versao}).status_code == 302
    atrib = db_app.um("SELECT id_atribuicao AS i FROM atribuicao WHERE id_maquina = %s AND data_fim IS NULL", (maq,))["i"]
    ecra = pagina(op.get(f"/operador/maquina/{maq}"))
    assert "REC-FLX" in ecra and "225" in ecra and "Iniciar lote" in ecra
    r = op.post("/operador/iniciar", {"id_atribuicao": atrib, "id_maquina": maq, "codigo_lote": "lflx-001"})
    assert "Lote iniciado" in segue(op, r)
    lote = db_app.um("SELECT * FROM execucao WHERE codigo_lote = 'LFLX-001'")  # o código guarda-se em maiúsculas
    assert lote["estado"] == "EM_CURSO" and lote["quantidade"] is None
    r = op.post(f"/operador/lotes/{lote['id_execucao']}/terminar", {"resultado": "concluir", "quantidade": "1234", "observacoes": "Sem problemas"})
    assert "Lote concluído" in segue(op, r)
    lote = db_app.um("SELECT * FROM execucao WHERE codigo_lote = 'LFLX-001'")
    assert (lote["estado"], lote["quantidade"]) == ("CONCLUIDA", 1234) and lote["fim"] is not None

    # rastreabilidade: máquina, versão, aprovador e valores usados
    html = pagina(apr.get("/lotes/LFLX-001"))
    for esperado in ("FLX-01", "Carlos Pinto", "Tiago Costa", "1234 peças", "Temperatura do cilindro", "225", "Tempo de ciclo"):
        assert esperado in html, esperado

    # auditoria: cada passo ficou registado, pela ordem em que aconteceu
    acoes = [l["acao"] for l in db_app.todos(
        "SELECT acao FROM auditoria WHERE detalhe LIKE '%%FLX%%' OR (entidade = 'EXECUCAO' AND id_entidade = %s) ORDER BY id_auditoria", (lote["id_execucao"],))]
    sequencia = ["CRIAR", "CRIAR", "CRIAR_VERSAO", "EDITAR_VERSAO", "SUBMETER", "APROVAR", "ATRIBUIR", "INICIAR_LOTE", "CONCLUIR_LOTE"]
    it = iter(acoes)
    assert all(passo in it for passo in sequencia), acoes


# ------------------------------------------------------- editor de versões

def test_editor_recusa_valores_invalidos_e_nao_grava_nada(entrar, db_app):
    tec = entrar("rmoreira")
    cil = pid(db_app, "Temperatura do cilindro")
    id_versao = nova_receita(tec, db_app, "REC-ED1", {cil: CILINDRO})
    casos = {
        "mínimo, nominal e máximo": ("230", "225", "220"),       # fora de ordem
        "limite absoluto": ("100", "225", "230"),                # mínimo abaixo de 150 °C
        "superior a 300": ("250", "280", "350"),                 # máximo acima de 300 °C
        "não é um número": ("abc", "225", "230"),
        "Indique": ("", "225", "230"),
    }
    for trecho, (mn, nom, mx) in casos.items():
        r = guardar(tec, id_versao, {cil: (mn, nom, mx)})
        assert r.status_code == 422, trecho
        assert trecho in pagina(r) or "RN07" in pagina(r), trecho
        assert 'aria-invalid="true"' in pagina(r)
        linha = db_app.um("SELECT valor_min, valor_nominal, valor_max FROM versao_parametro WHERE id_versao = %s", (id_versao,))
        assert (str(linha["valor_min"]), str(linha["valor_nominal"]), str(linha["valor_max"])) == ("220.000", "225.000", "230.000")


def test_editor_aceita_virgula_decimal_e_acrescenta_e_retira_linhas(entrar, db_app):
    tec = entrar("rmoreira")
    cil, ciclo, molde = (pid(db_app, n) for n in ("Temperatura do cilindro", "Tempo de ciclo", "Temperatura do molde"))
    id_versao = nova_receita(tec, db_app, "REC-ED2", {cil: ("220,5", "225,25", "230")})
    linha = db_app.um("SELECT valor_nominal FROM versao_parametro WHERE id_versao = %s AND id_parametro = %s", (id_versao, cil))
    assert str(linha["valor_nominal"]) == "225.250"
    # acrescenta uma linha pelo formulário e escreve as notas
    d = linhas_form({cil: ("220,5", "225,25", "230")})
    d.update({"novo_parametro": str(ciclo), "novo_min": "35", "novo_nom": "38", "novo_max": "41", "notas": "Duas linhas."})
    assert tec.post(f"/versoes/{id_versao}/editar", d).status_code == 302
    assert db_app.um("SELECT COUNT(*) AS n FROM versao_parametro WHERE id_versao = %s", (id_versao,))["n"] == 2
    assert db_app.um("SELECT notas FROM versao_receita WHERE id_versao = %s", (id_versao,))["notas"] == "Duas linhas."
    # o mesmo parâmetro não entra duas vezes (RN08)
    d = linhas_form({cil: ("220", "225", "230"), ciclo: CICLO})
    d.update({"novo_parametro": str(ciclo), "novo_min": "1", "novo_nom": "2", "novo_max": "3"})
    r = tec.post(f"/versoes/{id_versao}/editar", d)
    assert r.status_code == 422 and "RN08" in pagina(r)
    # retira uma linha
    d = linhas_form({cil: ("220", "225", "230"), ciclo: CICLO})
    d["remover"] = str(ciclo)
    assert tec.post(f"/versoes/{id_versao}/editar", d).status_code == 302
    assert [l["id_parametro"] for l in db_app.todos("SELECT id_parametro FROM versao_parametro WHERE id_versao = %s", (id_versao,))] == [cil]


def test_botao_por_omissao_do_editor_guarda_e_nao_retira(entrar, db_app):
    """Se o utilizador carregar em Enter, o formulário usa o primeiro botão: tem de ser o de guardar."""
    tec = entrar("rmoreira")
    cil = pid(db_app, "Temperatura do cilindro")
    id_versao = nova_receita(tec, db_app, "REC-ED3", {cil: CILINDRO})
    html = pagina(tec.get(f"/versoes/{id_versao}/editar"))
    html = html[html.index('id="form-versao"'):]
    primeiro = re.search(r"<button[^>]*type=\"submit\"[^>]*>(.*?)</button>", html, re.S)
    assert "Guardar rascunho" in primeiro.group(0) and 'name="remover"' not in primeiro.group(0)


def test_submeter_sem_parametros_e_recusado_rn06(entrar, db_app):
    tec = entrar("rmoreira")
    id_versao = nova_receita(tec, db_app, "REC-RN06")
    assert "RN06" in segue(tec, tec.post(f"/versoes/{id_versao}/submeter"))
    assert estado_versao(db_app, id_versao) == "RASCUNHO"


# ------------------------------------------------------------ aprovação

def test_rejeicao_exige_comentario_rn05(entrar, db_app):
    tec, apr = entrar("rmoreira"), entrar("cpinto")
    id_versao = nova_receita(tec, db_app, "REC-RN05", {pid(db_app, "Tempo de ciclo"): CICLO})
    tec.post(f"/versoes/{id_versao}/submeter")
    assert "RN05" in segue(apr, apr.post(f"/versoes/{id_versao}/decidir", {"decisao": "rejeitar", "comentario": "  "}))
    assert estado_versao(db_app, id_versao) == "EM_REVISAO"
    assert apr.post(f"/versoes/{id_versao}/decidir", {"decisao": "rejeitar", "comentario": "Tempo de ciclo demasiado curto."}).status_code == 302
    assert estado_versao(db_app, id_versao) == "REJEITADA"
    assert "Tempo de ciclo demasiado curto." in pagina(tec.get("/"))  # aparece no painel do técnico


def test_quem_criou_a_versao_nao_a_aprova_rn04(entrar, db_app):
    sofia, adm = entrar("salmeida"), entrar("admin")
    id_versao = nova_receita(sofia, db_app, "REC-RN04", {pid(db_app, "Tempo de ciclo"): CICLO})
    sofia.post(f"/versoes/{id_versao}/submeter")
    uid = db_app.um("SELECT id_utilizador AS i FROM utilizador WHERE username = 'salmeida'")["i"]
    dados = {"nome": "Sofia Almeida", "email": "sofia.almeida@fabrica.example", "ativo": "1"}
    try:
        assert adm.post(f"/utilizadores/{uid}", {**dados, "perfil": "APROVADOR"}).status_code == 302
        r = sofia.post(f"/versoes/{id_versao}/decidir", {"decisao": "aprovar"})
        assert "RN04" in segue(sofia, r)
        assert estado_versao(db_app, id_versao) == "EM_REVISAO"
        assert "não a pode aprovar nem rejeitar" in pagina(sofia.get(f"/versoes/{id_versao}"))
    finally:
        adm.post(f"/utilizadores/{uid}", {**dados, "perfil": "TECNICO"})
    assert db_app.um("SELECT perfil FROM utilizador WHERE id_utilizador = %s", (uid,))["perfil"] == "TECNICO"
    assert db_app.um("SELECT COUNT(*) AS n FROM auditoria WHERE acao = 'MUDAR_PERFIL' AND id_entidade = %s", (uid,))["n"] == 2


def test_aprovados_pendentes_aparecem_na_fila_do_aprovador(entrar, db_app):
    tec, apr = entrar("rmoreira"), entrar("cpinto")
    id_versao = nova_receita(tec, db_app, "REC-FILA", {pid(db_app, "Tempo de ciclo"): CICLO})
    assert "REC-FILA" not in pagina(apr.get("/aprovacoes"))
    tec.post(f"/versoes/{id_versao}/submeter")
    assert "REC-FILA" in pagina(apr.get("/aprovacoes"))


# ------------------------------------------------------- nova versão e comparação

def test_nova_versao_copia_os_valores_e_salta_parametros_desativados(entrar, db_app):
    tec = entrar("rmoreira")
    v1 = aprovada(entrar, db_app, "REC-CPY")
    receita = db_app.um("SELECT id_receita AS i FROM versao_receita WHERE id_versao = %s", (v1,))["i"]
    r = tec.post(f"/receitas/{receita}/versoes", {"copiar_de": str(v1)})
    v2 = int(re.search(r"/versoes/(\d+)/editar", r.headers["Location"]).group(1))
    dados = db_app.um("SELECT numero_versao, estado FROM versao_receita WHERE id_versao = %s", (v2,))
    assert (dados["numero_versao"], dados["estado"]) == (2, "RASCUNHO")
    assert db_app.um("SELECT COUNT(*) AS n FROM versao_parametro WHERE id_versao = %s", (v2,))["n"] == 2
    # com um parâmetro desativado, a cópia não o leva e o técnico é avisado
    ciclo = pid(db_app, "Tempo de ciclo")
    base = db_app.um("SELECT nome, unidade, limite_abs_min AS a, limite_abs_max AS b FROM parametro WHERE id_parametro = %s", (ciclo,))
    campos = {"nome": base["nome"], "unidade": base["unidade"], "limite_abs_min": str(base["a"]), "limite_abs_max": str(base["b"])}
    try:
        assert tec.post(f"/parametros/{ciclo}", {**campos, "ativo": "0"}).status_code == 302
        r = tec.post(f"/receitas/{receita}/versoes", {"copiar_de": str(v1)})
        v3 = int(re.search(r"/versoes/(\d+)/editar", r.headers["Location"]).group(1))
        assert db_app.um("SELECT COUNT(*) AS n FROM versao_parametro WHERE id_versao = %s", (v3,))["n"] == 1
        assert "não foram copiados" in pagina(tec.get(r.headers["Location"]))
    finally:
        tec.post(f"/parametros/{ciclo}", {**campos, "ativo": "1"})


def test_falha_a_meio_de_uma_operacao_nao_deixa_nada_gravado_rnf06(entrar, db_app, monkeypatch):
    """Criar uma versão com cópia faz três gravações: a versão, os parâmetros copiados e o registo de auditoria.
    Se a última falhar, as duas primeiras desfazem-se (tudo ou nada)."""
    from gesrec.servicos import auditoria

    tec = entrar("rmoreira")
    v1 = aprovada(entrar, db_app, "REC-RB")
    receita = db_app.um("SELECT id_receita AS i FROM versao_receita WHERE id_versao = %s", (v1,))["i"]

    def contagens():
        return tuple(db_app.um(f"SELECT COUNT(*) AS n FROM {t}")["n"] for t in ("versao_receita", "versao_parametro", "auditoria"))

    antes = contagens()

    def falha(*args, **kw):
        raise RuntimeError("falha provocada pelo teste")

    monkeypatch.setattr(auditoria, "registar", falha)
    assert tec.post(f"/receitas/{receita}/versoes", {"copiar_de": str(v1)}).status_code == 500
    assert contagens() == antes
    monkeypatch.undo()
    # sem a falha, a mesma operação grava as três coisas
    assert tec.post(f"/receitas/{receita}/versoes", {"copiar_de": str(v1)}).status_code == 302
    depois = contagens()
    assert (depois[0] - antes[0], depois[1] - antes[1], depois[2] - antes[2]) == (1, 2, 1)


def test_pagina_da_receita_mostra_o_historico_de_versoes_rf25(entrar, db_app):
    """A página de uma receita lista todas as versões, com o estado, quem as criou e quem decidiu."""
    receita = db_app.um("SELECT id_receita AS i FROM receita WHERE codigo = 'REC-001'")["i"]
    html = pagina(entrar("rmoreira").get(f"/receitas/{receita}"))
    for v in ("v1", "v2", "v3"):
        assert f"<b>{v}</b>" in html, v
    for esperado in ("Obsoleta", "Aprovada", "Em revisão", "Sofia Almeida", "Rui Moreira", "Carlos Pinto"):
        assert esperado in html, esperado


def test_comparar_versoes(entrar):
    html = pagina(entrar("rmoreira").get("/comparar?a=2&b=3"))
    resumo = dict(re.findall(r"<b>(\d+)</b><span>(\w+)</span>", html)[i][::-1] for i in range(4))
    assert resumo == {"alterados": "2", "acrescentados": "0", "retirados": "1", "iguais": "4"}
    assert "Alterado" in html and "Retirado" in html


def test_comparar_versoes_de_receitas_diferentes_e_recusado(entrar):
    tec = entrar("rmoreira")
    r = tec.get("/comparar?a=2&b=4")
    assert r.status_code == 302 and "mesma receita" in pagina(tec.get(r.headers["Location"]))


# ----------------------------------------------------------- atribuições

def test_atribuicao_regras_rn09_rn10(entrar, db_app):
    adm, tec = entrar("admin"), entrar("rmoreira")
    rascunho = nova_receita(tec, db_app, "REC-AT1", {pid(db_app, "Tempo de ciclo"): CICLO})
    maq = nova_maquina(adm, db_app, "ATR-01")
    assert "RN09: só se atribuem versões aprovadas" in segue(tec, tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": rascunho}))
    ok = aprovada(entrar, db_app, "REC-AT2")
    manut = nova_maquina(adm, db_app, "ATR-02", estado="EM_MANUTENCAO")
    assert "RN09: só se atribuem versões a máquinas ativas" in segue(tec, tec.post("/atribuicoes/nova", {"id_maquina": manut, "id_versao": ok}))
    assert tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": ok}).status_code == 302
    assert "RN10" in segue(tec, tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": ok}))
    assert db_app.um("SELECT COUNT(*) AS n FROM atribuicao WHERE id_maquina = %s", (maq,))["n"] == 1


def test_atribuicao_agendada_nao_e_vigente_ainda(entrar, db_app):
    adm, tec, op = entrar("admin"), entrar("rmoreira"), entrar("tcosta")
    maq = nova_maquina(adm, db_app, "ATR-03")
    v = aprovada(entrar, db_app, "REC-AT3")
    assert tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v, "inicio": "2999-01-01T08:00"}).status_code == 302
    assert "Agendada" in pagina(tec.get("/atribuicoes"))
    assert "não tem receita vigente" in pagina(op.get(f"/operador/maquina/{maq}"))


def test_revogar_atribuicao_rn11(entrar, db_app):
    adm, tec = entrar("admin"), entrar("rmoreira")
    maq = nova_maquina(adm, db_app, "ATR-04")
    v = aprovada(entrar, db_app, "REC-AT4")
    tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v})
    atrib = db_app.um("SELECT id_atribuicao AS i FROM atribuicao WHERE id_maquina = %s", (maq,))["i"]
    assert tec.post(f"/atribuicoes/{atrib}/revogar").status_code == 302
    assert db_app.um("SELECT data_fim FROM atribuicao WHERE id_atribuicao = %s", (atrib,))["data_fim"] is not None
    assert "RN11" in segue(tec, tec.post(f"/atribuicoes/{atrib}/revogar"))


def test_obsoletar_termina_atribuicoes_rn11(entrar, db_app):
    adm, tec, apr, op = entrar("admin"), entrar("rmoreira"), entrar("cpinto"), entrar("tcosta")
    maq = nova_maquina(adm, db_app, "OBS-01")
    v = aprovada(entrar, db_app, "REC-OBS")
    tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v})
    assert "Iniciar lote" in pagina(op.get(f"/operador/maquina/{maq}"))
    assert "RN05" in segue(apr, apr.post(f"/versoes/{v}/obsoletar", {"motivo": " "}))
    assert estado_versao(db_app, v) == "APROVADA"
    assert apr.post(f"/versoes/{v}/obsoletar", {"motivo": "Substituída por nova versão."}).status_code == 302
    assert estado_versao(db_app, v) == "OBSOLETA"
    assert db_app.um("SELECT COUNT(*) AS n FROM atribuicao WHERE id_versao = %s AND data_fim IS NULL", (v,))["n"] == 0
    html = pagina(op.get(f"/operador/maquina/{maq}"))
    assert "não tem receita vigente" in html and "Iniciar lote" not in html
    # uma versão obsoleta já não se atribui
    assert "RN09" in segue(tec, tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v}))


def test_nao_se_obsoleta_nem_revoga_com_lote_em_curso(entrar, db_app):
    adm, tec, apr, op = entrar("admin"), entrar("rmoreira"), entrar("cpinto"), entrar("tcosta")
    maq = nova_maquina(adm, db_app, "OBS-02")
    v = aprovada(entrar, db_app, "REC-OBS2")
    tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v})
    atrib = db_app.um("SELECT id_atribuicao AS i FROM atribuicao WHERE id_maquina = %s", (maq,))["i"]
    op.post("/operador/iniciar", {"id_atribuicao": atrib, "id_maquina": maq, "codigo_lote": "LOBS-001"})
    assert "lote em curso" in segue(apr, apr.post(f"/versoes/{v}/obsoletar", {"motivo": "Teste"}))
    assert "lote em curso" in segue(tec, tec.post(f"/atribuicoes/{atrib}/revogar"))
    assert estado_versao(db_app, v) == "APROVADA"


# --------------------------------------------------------------- operador

def test_operador_regras_rn12_rn13_rn14(entrar, db_app):
    adm, tec, op, op2 = entrar("admin"), entrar("rmoreira"), entrar("tcosta"), entrar("irocha")
    maq = nova_maquina(adm, db_app, "OPE-01")
    v = aprovada(entrar, db_app, "REC-OPE")
    tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v})
    atrib = db_app.um("SELECT id_atribuicao AS i FROM atribuicao WHERE id_maquina = %s", (maq,))["i"]
    iniciar = {"id_atribuicao": atrib, "id_maquina": maq}
    assert "Lote iniciado" in segue(op, op.post("/operador/iniciar", {**iniciar, "codigo_lote": "LOPE-001"}))
    # RN12: só um lote em curso por máquina
    assert "RN12: a máquina já tem um lote em curso" in segue(op2, op2.post("/operador/iniciar", {**iniciar, "codigo_lote": "LOPE-002"}))
    lote = db_app.um("SELECT id_execucao AS i FROM execucao WHERE codigo_lote = 'LOPE-001'")["i"]
    # a quantidade é obrigatória e tem de ser um número inteiro
    for mau in ("", "abc", "-5", "1,5"):
        assert "quantidade" in segue(op, op.post(f"/operador/lotes/{lote}/terminar", {"resultado": "concluir", "quantidade": mau})).lower()
    # outro operador pode terminar o lote (troca de turno); a auditoria diz quem foi
    assert "Lote concluído" in segue(op2, op2.post(f"/operador/lotes/{lote}/terminar", {"resultado": "concluir", "quantidade": "500"}))
    assert db_app.um("SELECT u.username FROM auditoria a JOIN utilizador u ON u.id_utilizador = a.id_utilizador "
                     "WHERE a.acao = 'CONCLUIR_LOTE' AND a.id_entidade = %s", (lote,))["username"] == "irocha"
    # RN13: um lote terminado não se altera
    assert "RN13" in segue(op, op.post(f"/operador/lotes/{lote}/terminar", {"resultado": "concluir", "quantidade": "999"}))
    assert db_app.um("SELECT quantidade FROM execucao WHERE id_execucao = %s", (lote,))["quantidade"] == 500
    # RN14: o código do lote é único
    assert "RN14" in segue(op, op.post("/operador/iniciar", {**iniciar, "codigo_lote": "LOPE-001"}))


def test_interromper_lote_exige_motivo(entrar, db_app):
    adm, tec, op = entrar("admin"), entrar("rmoreira"), entrar("tcosta")
    maq = nova_maquina(adm, db_app, "OPE-02")
    v = aprovada(entrar, db_app, "REC-OPE2")
    tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v})
    atrib = db_app.um("SELECT id_atribuicao AS i FROM atribuicao WHERE id_maquina = %s", (maq,))["i"]
    op.post("/operador/iniciar", {"id_atribuicao": atrib, "id_maquina": maq, "codigo_lote": "LOPE-010"})
    lote = db_app.um("SELECT id_execucao AS i FROM execucao WHERE codigo_lote = 'LOPE-010'")["i"]
    assert "motivo" in segue(op, op.post(f"/operador/lotes/{lote}/terminar", {"resultado": "interromper", "observacoes": ""}))
    assert db_app.um("SELECT estado FROM execucao WHERE id_execucao = %s", (lote,))["estado"] == "EM_CURSO"
    op.post(f"/operador/lotes/{lote}/terminar", {"resultado": "interromper", "observacoes": "Falha no molde."})
    e = db_app.um("SELECT estado, observacoes, fim FROM execucao WHERE id_execucao = %s", (lote,))
    assert (e["estado"], e["observacoes"]) == ("INTERROMPIDA", "Falha no molde.") and e["fim"] is not None


def test_nao_se_inicia_lote_em_maquina_em_manutencao_nem_com_atribuicao_terminada(entrar, db_app):
    adm, tec, op = entrar("admin"), entrar("rmoreira"), entrar("tcosta")
    maq = nova_maquina(adm, db_app, "OPE-03")
    v = aprovada(entrar, db_app, "REC-OPE3")
    tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v})
    atrib = db_app.um("SELECT id_atribuicao AS i FROM atribuicao WHERE id_maquina = %s", (maq,))["i"]
    campos = {"codigo": "OPE-03", "designacao": "Máquina OPE-03", "tipo": "Teste", "localizacao": ""}
    adm.post(f"/maquinas/{maq}", {**campos, "estado": "EM_MANUTENCAO"})
    assert "RN12: a máquina não está ativa" in segue(op, op.post("/operador/iniciar", {"id_atribuicao": atrib, "id_maquina": maq, "codigo_lote": "LOPE-020"}))
    adm.post(f"/maquinas/{maq}", {**campos, "estado": "ATIVA"})
    tec.post(f"/atribuicoes/{atrib}/revogar")
    assert "RN12" in segue(op, op.post("/operador/iniciar", {"id_atribuicao": atrib, "id_maquina": maq, "codigo_lote": "LOPE-021"}))
    assert db_app.um("SELECT COUNT(*) AS n FROM execucao WHERE codigo_lote IN ('LOPE-020', 'LOPE-021')")["n"] == 0


def test_codigo_de_lote_sugerido_segue_a_sequencia(entrar, db_app):
    op = entrar("tcosta")
    prefixo = db_app.um("SELECT CONCAT('L', DATE_FORMAT(NOW(), '%y%m'), '-') AS p")["p"]
    sugestao = re.search(r'name="codigo_lote" value="([^"]+)"', pagina(op.get("/operador/maquina/2"))).group(1)
    assert re.fullmatch(r"L\d{4}-\d{3}", sugestao) and sugestao.startswith(prefixo)
    numero = int(sugestao[-3:])
    db_app.exec("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) VALUES (%s, 4, 5)", (f"{prefixo}{numero + 40:03d}",))
    db_app.exec("UPDATE execucao SET estado = 'CONCLUIDA', quantidade = 1 WHERE codigo_lote = %s", (f"{prefixo}{numero + 40:03d}",))
    seguinte = re.search(r'name="codigo_lote" value="([^"]+)"', pagina(op.get("/operador/maquina/2"))).group(1)
    assert seguinte == f"{prefixo}{numero + 41:03d}"


# ------------------------------------------------------------- dados mestre

def test_maquinas_duplicadas_e_codigos_invalidos(entrar, db_app):
    adm = entrar("admin")
    base = {"designacao": "Teste", "tipo": "Teste", "estado": "ATIVA"}
    r = adm.post("/maquinas/nova", {**base, "codigo": "INJ-01"})
    assert r.status_code == 422 and "Já existe uma máquina com esse código" in pagina(r)
    for mau in ("A", "AB CD", "X;Y", "<x>"):
        assert adm.post("/maquinas/nova", {**base, "codigo": mau}).status_code == 422, mau
    r = adm.post("/maquinas/nova", {**base, "codigo": "inj-07"})
    assert r.status_code == 302 and db_app.um("SELECT codigo FROM maquina WHERE codigo = 'INJ-07'")


def test_editar_estado_da_maquina_fica_na_auditoria(entrar, db_app):
    adm = entrar("admin")
    maq = nova_maquina(adm, db_app, "EST-09")
    adm.post(f"/maquinas/{maq}", {"codigo": "EST-09", "designacao": "Máquina EST-09", "tipo": "Teste", "estado": "INATIVA"})
    assert db_app.um("SELECT estado FROM maquina WHERE id_maquina = %s", (maq,))["estado"] == "INATIVA"
    assert "ATIVA para INATIVA" in db_app.um("SELECT detalhe FROM auditoria WHERE entidade = 'MAQUINA' AND acao = 'EDITAR' AND id_entidade = %s", (maq,))["detalhe"]


def test_parametros_limites_e_duplicados(entrar, db_app):
    tec = entrar("rmoreira")
    r = tec.post("/parametros/novo", {"nome": "Caudal", "unidade": "l/min", "limite_abs_min": "50", "limite_abs_max": "10"})
    assert r.status_code == 422 and "limite absoluto mínimo" in pagina(r)
    r = tec.post("/parametros/novo", {"nome": "Caudal", "unidade": "l/min", "limite_abs_min": "1,5", "limite_abs_max": "90"})
    assert r.status_code == 302
    novo = db_app.um("SELECT * FROM parametro WHERE nome = 'Caudal'")
    assert str(novo["limite_abs_min"]) == "1.500"
    r = tec.post("/parametros/novo", {"nome": "Caudal", "unidade": "l/min"})
    assert r.status_code == 422 and "Já existe um parâmetro com esse nome" in pagina(r)
    r = tec.post("/parametros/novo", {"nome": "Sem limites", "unidade": "u"})
    assert r.status_code == 302 and db_app.um("SELECT limite_abs_min FROM parametro WHERE nome = 'Sem limites'")["limite_abs_min"] is None


def test_parametro_desativado_nao_se_oferece_no_editor(entrar, db_app):
    tec = entrar("rmoreira")
    tec.post("/parametros/novo", {"nome": "Parâmetro a desativar", "unidade": "u"})
    p = db_app.um("SELECT id_parametro AS i FROM parametro WHERE nome = 'Parâmetro a desativar'")["i"]
    id_versao = nova_receita(tec, db_app, "REC-PD")
    assert "Parâmetro a desativar" in pagina(tec.get(f"/versoes/{id_versao}/editar"))
    tec.post(f"/parametros/{p}", {"nome": "Parâmetro a desativar", "unidade": "u", "ativo": "0"})
    assert "Parâmetro a desativar" not in pagina(tec.get(f"/versoes/{id_versao}/editar"))


def test_utilizadores_validacoes(entrar, db_app):
    adm = entrar("admin")
    base = {"nome": "Ana Teste", "username": "ateste", "email": "ana.teste@fabrica.example", "perfil": "OPERADOR", "password": "Palavra12345"}
    for campo, valor, trecho in (("password", "curta1", "10 caracteres"), ("password", "somente-letras-aqui", "letras e de números"),
                                 ("password", "1234567890123", "letras e de números"), ("email", "sem-arroba", "e-mail"),
                                 ("username", "AB", "entre 3 e 30"), ("username", "tem espaço", "entre 3 e 30"),
                                 ("username", "rmoreira", "Já existe um utilizador"), ("perfil", "SUPER", "perfil")):
        r = adm.post("/utilizadores/novo", {**base, campo: valor})
        assert r.status_code == 422 and trecho in pagina(r), (campo, valor)
    assert db_app.um("SELECT COUNT(*) AS n FROM utilizador WHERE username = 'ateste'")["n"] == 0
    assert adm.post("/utilizadores/novo", base).status_code == 302
    novo = db_app.um("SELECT * FROM utilizador WHERE username = 'ateste'")
    assert novo["perfil"] == "OPERADOR" and novo["password_hash"].startswith("$2b$") and "Palavra12345" not in novo["password_hash"]


def test_administrador_nao_se_desativa_nem_muda_o_proprio_perfil(entrar, db_app):
    adm = entrar("admin")
    base = {"nome": "Marta Oliveira", "email": "marta.oliveira@fabrica.example"}
    assert "próprio perfil" in pagina(adm.post("/utilizadores/1", {**base, "perfil": "TECNICO", "ativo": "1"}))
    assert "próprio perfil" in pagina(adm.post("/utilizadores/1", {**base, "perfil": "ADMIN", "ativo": "0"}))
    assert db_app.um("SELECT perfil, ativo FROM utilizador WHERE id_utilizador = 1") == {"perfil": "ADMIN", "ativo": 1}


def test_alterar_a_propria_palavra_passe(entrar, anonimo):
    op = entrar("tcosta")
    for atual, nova, conf, trecho in (("errada", "NovaSenha2026", "NovaSenha2026", "atual não está certa"),
                                      (SENHA_ATUAL := "GesRec2026!", "curta1", "curta1", "10 caracteres"),
                                      ("GesRec2026!", "SemNumeros", "SemNumeros", "letras e de números"),
                                      ("GesRec2026!", "NovaSenha2026", "Outra2026Senha", "confirmação")):
        r = op.post("/conta", {"atual": atual, "nova": nova, "confirmacao": conf})
        assert r.status_code == 422 and trecho in pagina(r), trecho
    assert op.post("/conta", {"atual": "GesRec2026!", "nova": "NovaSenha2026", "confirmacao": "NovaSenha2026"}).status_code == 302
    assert anonimo.entrar("tcosta", "GesRec2026!").status_code == 401
    assert anonimo.entrar("tcosta", "NovaSenha2026").status_code == 302
    anonimo.post("/conta", {"atual": "NovaSenha2026", "nova": "GesRec2026!", "confirmacao": "GesRec2026!"})  # repõe


# ------------------------------------------------------------- auditoria

def test_auditoria_filtros_e_paginas(entrar, anonimo):
    anonimo.entrar("utilizador-que-nao-existe")
    apr = entrar("cpinto")
    html = pagina(apr.get("/auditoria"))
    assert "Desconhecido" in html  # tentativa de início de sessão sem conta
    por_acao = pagina(apr.get("/auditoria", query_string={"acao": "LOGIN_FALHADO"}))
    assert "<td>Login falhado</td>" in por_acao and "<td>Aprovar</td>" not in por_acao
    por_entidade = pagina(apr.get("/auditoria", query_string={"entidade": "VERSAO", "acao": "APROVAR"}))
    assert "<td>Aprovar</td>" in por_entidade and "<td>Login falhado</td>" not in por_entidade
    assert apr.get("/auditoria", query_string={"utilizador": "Carlos"}).status_code == 200
    assert "Data inválida" in pagina(apr.get("/auditoria", query_string={"de": "ontem"}))
    assert apr.get("/auditoria", query_string={"pagina": "abc"}).status_code == 200
    assert apr.get("/auditoria", query_string={"pagina": "9999"}).status_code == 200


def test_registos_de_auditoria_nao_se_alteram_nem_apagam(app, db_app):
    """Mesmo que a aplicação tivesse um erro, a conta que usa não tem permissão para mexer na auditoria."""
    import pymysql
    from gesrec.db import abrir
    bd = abrir(app.config)
    try:
        for sql in ("UPDATE auditoria SET detalhe = 'x'", "DELETE FROM auditoria"):
            with pytest.raises(pymysql.MySQLError) as e:
                bd.exec(sql)
            assert e.value.args[0] in (1142, 1644)
    finally:
        bd.fechar()


# ------------------------------------------------------------ exportações

def test_csv_da_versao(entrar):
    r = entrar("rmoreira").get("/versoes/2/exportar.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    assert 'filename="receita-REC-001-v2.csv"' in r.headers["Content-Disposition"]
    linhas = r.data.decode("utf-8-sig").splitlines()
    assert linhas[0] == "Receita;Versão;Estado;Parâmetro;Unidade;Mínimo;Nominal;Máximo"
    assert len(linhas) == 8 and "REC-001;2;APROVADA;Pressão de injeção;bar;930;980;1030" in linhas
    assert r.data.startswith(b"\xef\xbb\xbf")


def test_csv_neutraliza_formulas_em_nomes_de_parametros(entrar, db_app):
    tec = entrar("rmoreira")
    tec.post("/parametros/novo", {"nome": "=HYPERLINK(\"http://x\")", "unidade": "u"})
    p = db_app.um("SELECT id_parametro AS i FROM parametro WHERE nome LIKE '=HYPER%'")["i"]
    id_versao = nova_receita(tec, db_app, "REC-CSV", {p: ("1", "2", "3")})
    texto = tec.get(f"/versoes/{id_versao}/exportar.csv").data.decode("utf-8-sig")
    assert "'=HYPERLINK" in texto  # a fórmula ficou com um apóstrofo à frente, por isso o Excel trata-a como texto
    assert ';"=HYPER' not in texto and ";=HYPER" not in texto


def test_pdf_da_ficha_e_do_lote(entrar):
    tec, apr = entrar("rmoreira"), entrar("cpinto")
    ficha = tec.get("/versoes/2/ficha.pdf")
    relatorio = apr.get("/lotes/L2610-001/relatorio.pdf")
    for r in (ficha, relatorio):
        assert r.status_code == 200 and r.mimetype == "application/pdf" and r.data.startswith(b"%PDF") and len(r.data) > 1500
    if shutil.which("pdftotext"):
        texto = subprocess.run(["pdftotext", "-", "-"], input=ficha.data, capture_output=True).stdout.decode()
        assert "REC-001" in texto and "Pressão de injeção" in texto and "Carlos Pinto" in texto and "980" in texto
        texto = subprocess.run(["pdftotext", "-", "-"], input=relatorio.data, capture_output=True).stdout.decode()
        assert "L2610-001" in texto and "INJ-01" in texto and "4500" in texto


def test_lotes_pesquisa_e_filtros_rf23(entrar, db_app):
    """A lista de lotes pesquisa por código e filtra por estado, máquina e período."""
    apr = entrar("cpinto")

    def codigos(**filtros):
        return set(re.findall(r"L2\d{3}-\d{3}", pagina(apr.get("/lotes", query_string=filtros))))

    por_codigo = codigos(q="L2610")
    assert {"L2610-001", "L2610-002"} <= por_codigo and not {"L2609-001", "L2611-001"} & por_codigo
    interrompidos = codigos(estado="INTERROMPIDA")
    assert "L2610-002" in interrompidos and "L2610-001" not in interrompidos
    em_curso = codigos(estado="EM_CURSO")
    assert "L2612-001" in em_curso and "L2610-001" not in em_curso
    da_inj02 = codigos(maquina=str(idm(db_app, "INJ-02")))
    assert {"L2609-002", "L2610-002"} <= da_inj02 and "L2610-001" not in da_inj02
    setembro = codigos(de="2026-09-01", ate="2026-09-30")
    assert {"L2609-001", "L2609-002"} <= setembro and not {"L2610-001", "L2611-001", "L2612-001"} & setembro
    assert "Data inválida" in pagina(apr.get("/lotes", query_string={"de": "ontem"}))


def test_csv_de_lotes_e_da_auditoria(entrar):
    apr = entrar("cpinto")
    lotes = apr.get("/lotes/exportar.csv?estado=CONCLUIDA").data.decode("utf-8-sig").splitlines()
    assert lotes[0].startswith("Lote;Máquina;Receita;Versão;Operador")
    assert len(lotes) >= 1 + 5 and all(";CONCLUIDA;" in l for l in lotes[1:])  # os 5 de exemplo e os que outros testes criaram
    assert any(l.startswith("L2610-001;INJ-01;REC-001;2;") for l in lotes)
    assert not any(";EM_CURSO;" in l or ";INTERROMPIDA;" in l for l in lotes)
    auditoria = apr.get("/auditoria/exportar.csv?acao=APROVAR").data.decode("utf-8-sig").splitlines()
    assert auditoria[0] == "Quando;Utilizador;Ação;Entidade;Id;Detalhe"
    assert len(auditoria) > 1 and all(";APROVAR;" in l for l in auditoria[1:])


def test_envio_simulado_para_a_maquina(entrar, db_app):
    tec, adm = entrar("rmoreira"), entrar("admin")
    maq = nova_maquina(adm, db_app, "ENV-01")
    v = aprovada(entrar, db_app, "REC-ENV")
    assert "atribuídas a uma máquina" in segue(tec, tec.post(f"/versoes/{v}/enviar-maquina"))
    tec.post("/atribuicoes/nova", {"id_maquina": maq, "id_versao": v})
    html = pagina(tec.post(f"/versoes/{v}/enviar-maquina"))
    assert "&#34;maquina&#34;: &#34;ENV-01&#34;" in html and "Temperatura do cilindro" in html and "simulado" in html.lower()
