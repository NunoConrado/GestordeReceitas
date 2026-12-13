"""Testes de ponta a ponta, num navegador real (Chrome, através do Playwright).

Vão ao que os testes HTTP não veem: JavaScript, caixas de confirmação, política de segurança de conteúdo,
tipos de letra, tamanho dos botões no tablet e ecrãs pequenos. Se o Playwright ou o Chrome não estiverem
instalados, estes testes são ignorados.

Variável de ambiente: CHROME_PATH (por omissão /usr/bin/google-chrome).
"""
import os
import shutil
import threading

import pytest

playwright_sync = pytest.importorskip("playwright.sync_api")
CHROME = os.environ.get("CHROME_PATH", "/usr/bin/google-chrome")
if not (os.path.exists(CHROME) or shutil.which(CHROME)):
    pytest.skip("Chrome não encontrado (defina CHROME_PATH)", allow_module_level=True)

from werkzeug.serving import make_server  # noqa: E402

from conftest import SENHA  # noqa: E402


@pytest.fixture(scope="module")
def url(app):
    servidor = make_server("127.0.0.1", 0, app, threaded=True)
    fio = threading.Thread(target=servidor.serve_forever, daemon=True)
    fio.start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()


@pytest.fixture(scope="module")
def navegador():
    with playwright_sync.sync_playwright() as p:
        nav = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        yield nav
        nav.close()


class Ecra:
    """Uma página aberta no navegador, com o registo dos erros da consola."""

    def __init__(self, navegador, url, largura=1280, altura=900):
        self.ctx = navegador.new_context(viewport={"width": largura, "height": altura}, locale="pt-PT")
        self.p = self.ctx.new_page()
        self.p.set_default_timeout(5000)
        self.url = url
        self.erros = []
        self.p.on("console", lambda m: self.erros.append(m.text) if m.type == "error" else None)
        self.p.on("pageerror", lambda e: self.erros.append(str(e)))

    def entrar(self, utilizador):
        self.p.goto(self.url + "/entrar")
        self.p.fill("#username", utilizador)
        self.p.fill("#password", SENHA)
        self.p.click("button[type=submit]")
        self.p.wait_for_load_state("networkidle")
        return self

    def ir(self, caminho):
        self.p.goto(self.url + caminho)
        self.p.wait_for_load_state("networkidle")
        return self

    def fechar(self):
        self.ctx.close()


@pytest.fixture
def ecra(navegador, url):
    abertos = []

    def abrir(utilizador=None, **tamanho):
        e = Ecra(navegador, url, **tamanho)
        abertos.append(e)
        return e.entrar(utilizador) if utilizador else e
    yield abrir
    for e in abertos:
        e.fechar()


# ------------------------------------------------------------------ páginas

def test_paginas_carregam_sem_erros_na_consola_nem_violacoes_de_csp(ecra):
    paginas = {"rmoreira": ["/", "/receitas", "/versoes/2", "/versoes/7/editar", "/comparar?a=2&b=3", "/atribuicoes"],
               "tcosta": ["/", "/operador", "/operador/maquina/2"], "cpinto": ["/", "/versoes/3", "/lotes/L2610-001"],
               "admin": ["/utilizadores", "/auditoria"]}
    for utilizador, caminhos in paginas.items():
        e = ecra(utilizador)
        for c in caminhos:
            e.ir(c)
        assert e.erros == [], (utilizador, e.erros)


def test_tipos_de_letra_proprios_carregam(ecra):
    e = ecra("rmoreira").ir("/versoes/2")
    e.p.evaluate("document.fonts.ready")
    for familia in ("B612", "B612 Mono", "Barlow Semi Condensed"):
        assert e.p.evaluate(f"document.fonts.check('16px \"{familia}\"')"), familia


# -------------------------------------------------- verificação no editor

def test_editor_assinala_valores_invalidos_na_hora(ecra):
    e = ecra("rmoreira").ir("/versoes/7/editar")
    linha = e.p.locator("tr.linha-param").first
    nominal = linha.locator("input[data-campo=nom]")
    aviso = linha.locator(".erro-linha")
    assert aviso.is_hidden()
    nominal.fill("999")
    assert aviso.is_visible() and "mínimo ≤ nominal ≤ máximo" in aviso.inner_text()
    assert nominal.get_attribute("aria-invalid") == "true"
    nominal.fill("125")
    assert aviso.is_hidden() and nominal.get_attribute("aria-invalid") is None
    linha.locator("input[data-campo=max]").fill("999")  # acima do limite absoluto (250 °C)
    assert "superior a 250" in aviso.inner_text()


def test_enter_no_editor_guarda_em_vez_de_retirar_uma_linha(ecra, db_app):
    antes = db_app.um("SELECT COUNT(*) AS n FROM versao_parametro WHERE id_versao = 7")["n"]
    e = ecra("rmoreira").ir("/versoes/7/editar")
    e.p.locator("tr.linha-param").first.locator("input[data-campo=nom]").press("Enter")
    e.p.wait_for_load_state("networkidle")
    assert "Rascunho guardado" in e.p.inner_text("main")
    assert db_app.um("SELECT COUNT(*) AS n FROM versao_parametro WHERE id_versao = 7")["n"] == antes


# -------------------------------------------------------- confirmações

def test_concluir_lote_pede_quantidade_e_confirmacao(ecra, db_app):
    e = ecra("tcosta").ir("/operador/maquina/1")
    assert "L2612-001" in e.p.inner_text("main")
    e.p.click("button[value=concluir]")  # sem quantidade: o navegador pede o campo e não abre a caixa
    assert not e.p.locator("dialog[open]").count()
    assert e.p.evaluate("document.getElementById('quantidade').validationMessage") != ""
    e.p.fill("#quantidade", "3200")
    e.p.click("button[value=concluir]")
    assert e.p.locator("dialog[open]").count() == 1
    assert "L2612-001" in e.p.inner_text("#dlg-texto")
    e.p.click("#dlg-cancelar")
    assert db_app.um("SELECT estado FROM execucao WHERE codigo_lote = 'L2612-001'")["estado"] == "EM_CURSO"
    e.p.click("button[value=concluir]")
    e.p.click("#dlg-ok")
    e.p.wait_for_load_state("networkidle")
    assert "Lote concluído" in e.p.inner_text("main")
    assert db_app.um("SELECT estado, quantidade FROM execucao WHERE codigo_lote = 'L2612-001'") == {"estado": "CONCLUIDA", "quantidade": 3200}


def test_rejeitar_versao_exige_comentario_e_confirmacao(ecra, db_app):
    e = ecra("cpinto").ir("/versoes/3")
    e.p.click("button[value=rejeitar]")
    assert not e.p.locator("dialog[open]").count()
    assert e.p.evaluate("document.getElementById('comentario').validationMessage") != ""
    e.p.fill("#comentario", "Pressão fora do que o fornecedor recomenda.")
    e.p.click("button[value=rejeitar]")
    assert e.p.locator("dialog[open]").count() == 1
    e.p.click("#dlg-ok")
    e.p.wait_for_load_state("networkidle")
    assert "Versão rejeitada" in e.p.inner_text("main")
    assert db_app.um("SELECT estado FROM versao_receita WHERE id_versao = 3")["estado"] == "REJEITADA"


def test_dialogo_fecha_com_escape_sem_executar_a_acao(ecra, db_app):
    e = ecra("rmoreira").ir("/atribuicoes")
    botao = e.p.locator("button:has-text('Terminar')").first
    botao.click()
    assert e.p.locator("dialog[open]").count() == 1
    e.p.keyboard.press("Escape")
    assert e.p.locator("dialog[open]").count() == 0
    assert db_app.um("SELECT COUNT(*) AS n FROM atribuicao WHERE data_fim IS NULL")["n"] >= 1


# ------------------------------------------------ tablet, telemóvel, teclado

def test_ecra_do_operador_no_tablet_tem_alvos_grandes_e_nao_transborda(ecra):
    e = ecra("tcosta", largura=1024, altura=768).ir("/operador/maquina/2")
    for seletor in ("a.btn, button.btn", "input[name=codigo_lote]"):
        for el in e.p.locator(seletor).all():
            if el.is_visible():
                caixa = el.bounding_box()
                assert caixa["height"] >= 44, (seletor, caixa)
    assert e.p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    tamanho = e.p.evaluate("parseFloat(getComputedStyle(document.querySelector('.valores-op .nom')).fontSize)")
    assert tamanho >= 30  # o valor a usar lê-se de longe


def test_ecra_do_operador_abre_no_topo_com_o_foco_no_codigo_do_lote(ecra):
    """O leitor de códigos de barras escreve no campo do lote, mas a página não salta para o fim."""
    e = ecra("tcosta", largura=1024, altura=768).ir("/operador/maquina/2")
    assert e.p.evaluate("window.scrollY") == 0
    assert e.p.evaluate("document.activeElement.name") == "codigo_lote"
    assert e.p.evaluate("document.querySelector('[autofocus]') === null")


def test_operador_chega_a_receita_da_maquina_em_poucos_cliques_rnf03(ecra):
    """Depois de iniciar sessão (que não conta), o Operador chega à receita da máquina em, no máximo, 3 cliques.
    Há dois caminhos: a máquina no próprio início (1 clique) e o menu «Receita da máquina» e o botão «Abrir» (2 cliques)."""
    e = ecra("tcosta")
    e.p.get_by_role("link", name="INJ-01").first.click()  # 1.º clique
    e.p.wait_for_load_state("networkidle")
    assert e.p.get_by_text("Temperatura do cilindro").first.is_visible()

    e.ir("/")
    e.p.get_by_role("link", name="Receita da máquina").click()  # 1.º clique
    e.p.wait_for_load_state("networkidle")
    e.p.locator(".cartao-op", has_text="INJ-01").get_by_role("link", name="Abrir").click()  # 2.º clique
    e.p.wait_for_load_state("networkidle")
    assert e.p.get_by_text("Temperatura do cilindro").first.is_visible()


@pytest.mark.parametrize("caminho, utilizador", [("/receitas", "rmoreira"), ("/versoes/2", "rmoreira"), ("/operador", "tcosta"),
                                                 ("/comparar?a=2&b=3", "rmoreira"), ("/auditoria", "admin")])
def test_ecras_pequenos_nao_transbordam_na_horizontal(ecra, caminho, utilizador):
    e = ecra(utilizador, largura=390, altura=800).ir(caminho)
    assert e.p.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), caminho


def test_foco_do_teclado_fica_visivel_e_ha_ligacao_para_saltar(ecra):
    e = ecra("rmoreira").ir("/receitas")
    e.p.keyboard.press("Tab")
    ativo = e.p.evaluate("document.activeElement.className")
    assert "salto" in ativo
    e.p.keyboard.press("Tab")
    contorno = e.p.evaluate("(() => { const s = getComputedStyle(document.activeElement); return [s.outlineStyle, parseFloat(s.outlineWidth)]; })()")
    assert contorno[0] != "none" and contorno[1] >= 2


@pytest.mark.parametrize("caminho, utilizador", [("/", "rmoreira"), ("/receitas/1", "rmoreira"), ("/versoes/7/editar", "rmoreira"), ("/versoes/3", "cpinto"),
                                                 ("/lotes", "cpinto"), ("/operador/maquina/2", "tcosta"), ("/utilizadores/novo", "admin")])
def test_letra_visivel_nunca_fica_abaixo_de_14_px_ri10(ecra, caminho, utilizador):
    """RI10: nenhum texto visível tem menos de 14 px (o texto corrente tem 15 px e as etiquetas 14 px)."""
    e = ecra(utilizador).ir(caminho)
    pequenos = e.p.evaluate("""
    (() => {
      const res = [];
      const nos = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      while (nos.nextNode()) {
        const n = nos.currentNode;
        if (!n.textContent.trim()) continue;
        const el = n.parentElement;
        if (!el || el.closest('script, style, svg, noscript, .so-leitor') || el.offsetParent === null) continue;  // .so-leitor: só para leitores de ecrã
        const tam = parseFloat(getComputedStyle(el).fontSize);
        if (tam < 14) res.push([tam, el.className || el.tagName, n.textContent.trim().slice(0, 30)]);
      }
      return res.slice(0, 5);
    })()
    """)
    assert pequenos == [], pequenos


def test_contraste_do_texto_principal(ecra):
    """O texto e as etiquetas de estado têm de cumprir o contraste AA (4,5 para 1) do WCAG."""
    e = ecra("rmoreira").ir("/versoes/2")
    codigo = """
    (() => {
      const lum = c => { const [r,g,b] = c.match(/\\d+(\\.\\d+)?/g).slice(0,3).map(Number).map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*r+0.7152*g+0.0722*b; };
      const fundo = el => { while (el) { const c = getComputedStyle(el).backgroundColor; if (!/rgba\\(.*, 0\\)|transparent/.test(c)) return c; el = el.parentElement; } return 'rgb(255,255,255)'; };
      const res = [];
      for (const el of document.querySelectorAll('main p, main td, main th, main dd, main dt, main h1, .selo, .btn, .principal a, .migalhas a')) {
        if (!el.textContent.trim() || el.offsetParent === null) continue;
        const a = lum(getComputedStyle(el).color), b = lum(fundo(el));
        const r = (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
        res.push([r, el.className || el.tagName, el.textContent.trim().slice(0,30)]);
      }
      return res.sort((x,y) => x[0]-y[0]).slice(0,3);
    })()
    """
    piores = e.p.evaluate(codigo)
    assert piores[0][0] >= 4.5, piores
