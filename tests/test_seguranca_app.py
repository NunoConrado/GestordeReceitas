"""Testes de segurança e de permissões da aplicação (RS01 a RS16)."""
import re

import bcrypt
import pytest

from conftest import SENHA

PAGINAS_PROTEGIDAS = ["/", "/receitas", "/versoes/2", "/utilizadores", "/maquinas", "/parametros", "/atribuicoes",
                      "/aprovacoes", "/operador", "/execucoes", "/lotes", "/lotes/L2610-001", "/auditoria", "/conta",
                      "/versoes/2/ficha.pdf", "/versoes/2/exportar.csv", "/auditoria/exportar.csv"]


# ------------------------------------------------------------ início de sessão

def test_login_certo_vai_para_o_painel(anonimo):
    r = anonimo.entrar("rmoreira")
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    assert anonimo.get("/").status_code == 200


@pytest.mark.parametrize("utilizador, senha", [("rmoreira", "errada-1234"), ("naoexiste", SENHA), ("", ""), ("admin' --", "x")])
def test_login_errado_da_sempre_a_mesma_mensagem(anonimo, utilizador, senha):
    r = anonimo.entrar(utilizador, senha)
    assert r.status_code == 401
    assert "Nome de utilizador ou palavra-passe incorretos." in r.get_data(as_text=True)


def test_resumo_da_palavra_passe_e_bcrypt_e_nao_o_texto(db_app):
    for u in db_app.todos("SELECT username, password_hash FROM utilizador"):
        assert u["password_hash"].startswith("$2b$"), u["username"]
        assert SENHA not in u["password_hash"]
        assert bcrypt.checkpw(SENHA.encode(), u["password_hash"].encode())


def test_bloqueio_apos_cinco_tentativas_falhadas(anonimo, entrar, db_app):
    for _ in range(5):
        assert anonimo.entrar("irocha", "errada-1234").status_code == 401
    r = anonimo.entrar("irocha", SENHA)  # mesmo com a palavra-passe certa
    assert r.status_code == 401
    assert "Conta bloqueada" in r.get_data(as_text=True)
    acoes = [l["acao"] for l in db_app.todos(
        "SELECT a.acao FROM auditoria a JOIN utilizador u ON u.id_utilizador = a.id_utilizador "
        "WHERE u.username = 'irocha' ORDER BY a.id_auditoria")]
    assert acoes.count("LOGIN_FALHADO") == 5 and "BLOQUEIO" in acoes
    # o administrador repõe a palavra-passe e a conta volta a funcionar
    admin = entrar("admin")
    uid = db_app.um("SELECT id_utilizador AS i FROM utilizador WHERE username = 'irocha'")["i"]
    r = admin.post(f"/utilizadores/{uid}", {"nome": "Inês Rocha", "email": "ines.rocha@fabrica.example",
                                            "perfil": "OPERADOR", "ativo": "1", "password": "NovaSenha2026"})
    assert r.status_code == 302
    assert anonimo.entrar("irocha", "NovaSenha2026").status_code == 302


def test_conta_desativada_nao_entra(entrar, anonimo, db_app):
    admin = entrar("admin")
    uid = db_app.um("SELECT id_utilizador AS i FROM utilizador WHERE username = 'salmeida'")["i"]
    admin.post(f"/utilizadores/{uid}", {"nome": "Sofia Almeida", "email": "sofia.almeida@fabrica.example",
                                        "perfil": "TECNICO", "ativo": "0"})
    r = anonimo.entrar("salmeida")
    assert r.status_code == 401 and "desativada" in r.get_data(as_text=True)


def test_sair_faz_post_e_apaga_a_sessao(entrar):
    cli = entrar("rmoreira")
    assert cli.get("/sair").status_code == 405
    assert cli.post("/sair").status_code == 302
    assert cli.get("/receitas").status_code == 302  # já não está autenticado


def test_sessao_expira_por_inatividade(entrar):
    cli = entrar("rmoreira")
    assert cli.get("/receitas").status_code == 200
    with cli.c.session_transaction() as s:
        s["ultimo"] -= 31 * 60
    r = cli.get("/receitas", follow_redirects=True)
    assert "A sessão terminou por inatividade" in r.get_data(as_text=True)
    assert r.request.path == "/entrar"


def test_sessao_dentro_do_prazo_continua(entrar):
    cli = entrar("rmoreira")
    with cli.c.session_transaction() as s:
        s["ultimo"] -= 20 * 60
    assert cli.get("/receitas").status_code == 200


def test_id_de_sessao_muda_ao_entrar(anonimo):
    anonimo.get("/entrar")
    antes = anonimo.token()
    anonimo.entrar("rmoreira")
    assert anonimo.token() != antes


@pytest.mark.parametrize("pagina", PAGINAS_PROTEGIDAS)
def test_paginas_pedem_autenticacao(anonimo, pagina):
    r = anonimo.get(pagina)
    assert r.status_code == 302 and "/entrar" in r.headers["Location"]


def test_proximo_so_aceita_caminhos_locais(anonimo):
    for mau in ("//exemplo.org", "https://exemplo.org", "/\\exemplo.org", "javascript:alert(1)"):
        anonimo.c.get("/sair")
        r = anonimo.post(f"/entrar?proximo={mau}", {"username": "rmoreira", "password": SENHA})
        assert r.status_code == 302 and r.headers["Location"] == "/", mau
        anonimo.post("/sair")
    r = anonimo.post("/entrar?proximo=/receitas", {"username": "rmoreira", "password": SENHA})
    assert r.headers["Location"] == "/receitas"


# ------------------------------------------------------------------------ CSRF

def test_post_sem_codigo_csrf_e_recusado(entrar):
    cli = entrar("rmoreira")
    r = cli.post("/receitas/nova", {"codigo": "REC-CSRF", "nome": "x", "produto": "y"}, csrf=False)
    assert r.status_code == 400 and "formulário" in r.get_data(as_text=True)


def test_post_com_codigo_csrf_errado_e_recusado(entrar, db_app):
    cli = entrar("rmoreira")
    r = cli.post("/receitas/nova", {"csrf": "inventado", "codigo": "REC-CSRF", "nome": "Receita", "produto": "y"})
    assert r.status_code == 400
    assert db_app.um("SELECT COUNT(*) AS n FROM receita WHERE codigo = 'REC-CSRF'")["n"] == 0


def test_login_tambem_exige_csrf(anonimo):
    assert anonimo.post("/entrar", {"username": "rmoreira", "password": SENHA}, csrf=False).status_code == 400


def test_codigo_csrf_aceite_no_cabecalho(entrar):
    cli = entrar("rmoreira")
    r = cli.c.post("/sair", headers={"X-CSRF-Token": cli.token()})
    assert r.status_code == 302


# ------------------------------------------------------------------ cabeçalhos

def test_cabecalhos_de_seguranca(anonimo):
    r = anonimo.get("/entrar")
    h = r.headers
    assert "script-src 'self'" in h["Content-Security-Policy"] and "frame-ancestors 'none'" in h["Content-Security-Policy"]
    assert "unsafe-inline" not in h["Content-Security-Policy"]
    assert h["X-Content-Type-Options"] == "nosniff" and h["X-Frame-Options"] == "DENY"
    assert h["Cache-Control"] == "no-store"
    cookie = r.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_paginas_sem_estilos_nem_scripts_inline(entrar):
    """A política de segurança de conteúdo não aceita código inline, por isso nenhum ecrã o pode ter."""
    paginas = {"rmoreira": ["/", "/receitas", "/versoes/2", "/versoes/7/editar", "/parametros", "/atribuicoes", "/comparar?a=2&b=3"],
               "cpinto": ["/", "/versoes/3", "/aprovacoes", "/auditoria", "/lotes/L2610-001"],
               "tcosta": ["/", "/operador", "/operador/maquina/2", "/execucoes"],
               "admin": ["/", "/utilizadores", "/utilizadores/novo", "/maquinas", "/conta"]}
    for utilizador, urls in paginas.items():
        cli = entrar(utilizador)
        for url in urls:
            html = cli.get(url).get_data(as_text=True)
            assert not re.search(r"\sstyle\s*=", html), f"{url}: atributo style"
            assert not re.search(r"\son[a-z]+\s*=", html), f"{url}: manipulador de evento inline"
            assert not re.search(r"<script(?![^>]*\ssrc=)", html), f"{url}: script inline"
            assert "<style" not in html, f"{url}: elemento style"


# ------------------------------------------------- matriz de permissões (RS04)

PERMITIDO = 200
PROIBIDO = 403
MATRIZ = [
    # operador
    ("tcosta", "/operador", 200), ("tcosta", "/operador/maquina/1", 200), ("tcosta", "/execucoes", 200), ("tcosta", "/conta", 200),
    ("tcosta", "/receitas", 403), ("tcosta", "/versoes/2", 403), ("tcosta", "/utilizadores", 403), ("tcosta", "/maquinas", 403),
    ("tcosta", "/parametros", 403), ("tcosta", "/atribuicoes", 403), ("tcosta", "/aprovacoes", 403), ("tcosta", "/lotes", 403),
    ("tcosta", "/lotes/L2610-001", 403), ("tcosta", "/auditoria", 403), ("tcosta", "/comparar?a=2&b=3", 403),
    ("tcosta", "/versoes/2/ficha.pdf", 403), ("tcosta", "/versoes/2/exportar.csv", 403), ("tcosta", "/receitas/nova", 403),
    # técnico de processo
    ("rmoreira", "/receitas", 200), ("rmoreira", "/receitas/1", 200), ("rmoreira", "/versoes/2", 200), ("rmoreira", "/parametros", 200),
    ("rmoreira", "/maquinas", 200), ("rmoreira", "/atribuicoes", 200), ("rmoreira", "/comparar?a=2&b=3", 200), ("rmoreira", "/lotes", 200),
    ("rmoreira", "/versoes/2/ficha.pdf", 200), ("rmoreira", "/versoes/2/exportar.csv", 200), ("rmoreira", "/receitas/nova", 200),
    ("rmoreira", "/utilizadores", 403), ("rmoreira", "/aprovacoes", 403), ("rmoreira", "/auditoria", 403), ("rmoreira", "/operador", 403),
    ("rmoreira", "/execucoes", 403), ("rmoreira", "/auditoria/exportar.csv", 403),
    # aprovador
    ("cpinto", "/aprovacoes", 200), ("cpinto", "/receitas", 200), ("cpinto", "/versoes/3", 200), ("cpinto", "/lotes", 200),
    ("cpinto", "/lotes/L2610-001", 200), ("cpinto", "/lotes/L2610-001/relatorio.pdf", 200), ("cpinto", "/auditoria", 200),
    ("cpinto", "/auditoria/exportar.csv", 200), ("cpinto", "/comparar?a=3&b=2", 200), ("cpinto", "/versoes/3/ficha.pdf", 200),
    ("cpinto", "/utilizadores", 403), ("cpinto", "/maquinas", 403), ("cpinto", "/parametros", 403), ("cpinto", "/atribuicoes", 403),
    ("cpinto", "/operador", 403), ("cpinto", "/execucoes", 403), ("cpinto", "/receitas/nova", 403), ("cpinto", "/versoes/7/editar", 403),
    # administrador
    ("admin", "/utilizadores", 200), ("admin", "/utilizadores/novo", 200), ("admin", "/maquinas", 200), ("admin", "/maquinas/nova", 200),
    ("admin", "/lotes", 200), ("admin", "/lotes/L2610-001", 200), ("admin", "/auditoria", 200), ("admin", "/auditoria/exportar.csv", 200),
    ("admin", "/receitas", 403), ("admin", "/versoes/2", 403), ("admin", "/parametros", 403), ("admin", "/atribuicoes", 403),
    ("admin", "/aprovacoes", 403), ("admin", "/operador", 403), ("admin", "/comparar?a=2&b=3", 403), ("admin", "/receitas/nova", 403),
    ("admin", "/versoes/2/ficha.pdf", 403),
]


@pytest.mark.parametrize("utilizador, url, esperado", MATRIZ)
def test_matriz_de_permissoes_get(entrar, utilizador, url, esperado):
    assert entrar(utilizador).get(url).status_code == esperado


ACOES_PROIBIDAS = [
    # (utilizador, url, dados): ações que mudam dados e que o perfil não pode fazer
    ("tcosta", "/receitas/nova", {"codigo": "REC-X1", "nome": "Receita", "produto": "P"}),
    ("tcosta", "/parametros/novo", {"nome": "Parâmetro X", "unidade": "u"}),
    ("tcosta", "/atribuicoes/nova", {"id_maquina": "5", "id_versao": "2"}),
    ("tcosta", "/versoes/3/decidir", {"decisao": "aprovar"}),
    ("rmoreira", "/versoes/3/decidir", {"decisao": "aprovar"}),
    ("rmoreira", "/utilizadores/novo", {"nome": "X", "username": "xx1", "email": "x@x.pt", "perfil": "ADMIN", "password": "Abcdefghi12"}),
    ("cpinto", "/versoes/7/submeter", {}),
    ("cpinto", "/atribuicoes/nova", {"id_maquina": "5", "id_versao": "2"}),
    ("cpinto", "/maquinas/nova", {"codigo": "XX-01", "designacao": "d", "tipo": "t"}),
    ("admin", "/atribuicoes/nova", {"id_maquina": "5", "id_versao": "2"}),
    ("admin", "/versoes/3/decidir", {"decisao": "aprovar"}),
    ("admin", "/operador/iniciar", {"id_atribuicao": "4", "id_maquina": "2", "codigo_lote": "L9999-001"}),
    ("rmoreira", "/operador/iniciar", {"id_atribuicao": "4", "id_maquina": "2", "codigo_lote": "L9999-002"}),
]


@pytest.mark.parametrize("utilizador, url, dados", ACOES_PROIBIDAS)
def test_acoes_proibidas_dao_403_e_nao_gravam(entrar, db_app, utilizador, url, dados):
    cli = entrar(utilizador)  # o início de sessão também fica na auditoria, por isso mede-se depois dele

    def estado():
        return (db_app.um("SELECT COUNT(*) AS n FROM auditoria")["n"],
                db_app.um("SELECT COUNT(*) AS n FROM receita")["n"],
                db_app.um("SELECT COUNT(*) AS n FROM execucao")["n"],
                db_app.um("SELECT COUNT(*) AS n FROM atribuicao")["n"],
                db_app.um("SELECT estado FROM versao_receita WHERE id_versao = 3")["estado"])
    antes = estado()
    assert cli.post(url, dados).status_code == 403
    assert estado() == antes


def test_menu_so_mostra_o_que_o_perfil_pode_usar(entrar):
    html = entrar("tcosta").get("/").get_data(as_text=True)
    assert "Receita da máquina" in html and "Os meus lotes" in html
    for escondido in ("Utilizadores", "Auditoria", "Parâmetros", "Aprovações"):
        assert f">{escondido}</a>" not in html
    html = entrar("admin").get("/").get_data(as_text=True)
    assert ">Utilizadores</a>" in html and ">Receitas</a>" not in html


# ------------------------------------------------------- entradas maliciosas

INJECOES = ["' OR '1'='1", "'; DROP TABLE utilizador; --", "%' UNION SELECT password_hash FROM utilizador -- ", "\\", "%", "_"]


@pytest.mark.parametrize("q", INJECOES)
def test_pesquisas_resistem_a_injecao_de_sql(entrar, db_app, q):
    tec, adm = entrar("rmoreira"), entrar("admin")
    for cli, url in ((tec, "/receitas"), (tec, "/parametros"), (tec, "/maquinas"), (adm, "/utilizadores"), (adm, "/lotes"), (adm, "/auditoria")):
        r = cli.get(url, query_string={"q": q, "utilizador": q})
        assert r.status_code == 200, url
        assert "$2b$" not in r.get_data(as_text=True)  # nenhum resumo de palavra-passe foi parar à página
    assert db_app.um("SELECT COUNT(*) AS n FROM utilizador")["n"] >= 6


def test_curingas_do_like_nao_devolvem_tudo(entrar):
    adm = entrar("admin")
    html = adm.get("/maquinas", query_string={"q": "%"}).get_data(as_text=True)
    assert "Nenhuma máquina corresponde" in html
    html = adm.get("/maquinas", query_string={"q": "INJ"}).get_data(as_text=True)
    assert "INJ-01" in html and "EST-01" not in html


def test_texto_do_utilizador_aparece_escapado(entrar, db_app):
    adm = entrar("admin")
    r = adm.post("/maquinas/nova", {"codigo": "XSS-01", "designacao": "<script>alert(1)</script>", "tipo": "<img src=x onerror=alert(1)>",
                                    "localizacao": '"><b>x</b>', "estado": "ATIVA"})
    assert r.status_code == 302
    html = adm.get("/maquinas", query_string={"q": "XSS"}).get_data(as_text=True)
    assert "<script>alert(1)" not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<img src=x" not in html and "onerror" not in re.sub(r"&lt;.*?&gt;", "", html)


def test_pedido_demasiado_grande_e_recusado(entrar):
    r = entrar("rmoreira").post("/receitas/nova", {"codigo": "REC-GRANDE", "nome": "x" * 300_000, "produto": "y"})
    assert r.status_code == 413


def test_ecra_de_entrada_so_mostra_contas_e_palavra_passe_em_modo_de_demonstracao(anonimo, app, monkeypatch):
    # por omissão (instalação real) o ecrã de entrada não revela nenhuma conta nem a palavra-passe de exemplo
    assert app.config["MODO_DEMONSTRACAO"] is False
    texto = anonimo.get("/entrar").get_data(as_text=True)
    assert SENHA not in texto and "rmoreira" not in texto and "demonstração" not in texto
    # numa instalação de demonstração (GESREC_DEMO=1) a nota aparece
    monkeypatch.setitem(app.config, "MODO_DEMONSTRACAO", True)
    texto = anonimo.get("/entrar").get_data(as_text=True)
    assert "Instalação de demonstração" in texto and SENHA in texto


def test_identificadores_invalidos_dao_404(entrar):
    tec = entrar("rmoreira")
    for url in ("/versoes/99999", "/receitas/99999", "/parametros/99999", "/versoes/abc", "/lotes/NAOEXISTE"):
        assert tec.get(url).status_code in (404,), url


def test_erro_de_regra_nao_mostra_detalhes_internos(entrar):
    r = entrar("rmoreira").get("/versoes/99999")
    texto = r.get_data(as_text=True)
    assert "Traceback" not in texto and "pymysql" not in texto and "SELECT" not in texto
