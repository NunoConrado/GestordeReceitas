"""Tira as capturas de ecrã da aplicação em funcionamento, com os dados de demonstração.

Uso (com a aplicação a correr em http://127.0.0.1:5000 e o Chrome instalado):
    python scripts/capturar_ecras.py [pasta_de_saida]

Escreve ficheiros PNG numerados. Serve para o relatório e para quem quiser ver os ecrãs sem instalar nada.
Nada do que o script faz altera os dados: as confirmações ficam por confirmar e o editor não chega a guardar.
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("GESREC_URL", "http://127.0.0.1:5000")
CHROME = os.environ.get("CHROME_PATH", "/usr/bin/google-chrome")
SENHA = "GesRec2026!"
SAIDA = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/capturas")


# --------------------------------------------------------- passos antes da captura

def erro_no_editor(pg):
    """Escreve um valor nominal fora da faixa para mostrar a validação na hora."""
    linha = pg.locator("tr.linha-param").first
    linha.locator("input[data-campo=nom]").fill("999")
    linha.locator("input[data-campo=max]").fill("1200")


def pedir_confirmacao(pg):
    """Escreve o comentário e carrega em «Rejeitar» para abrir a caixa de confirmação."""
    pg.fill("#comentario", "A pressão de injeção está acima do que o fornecedor do material recomenda.")
    pg.click("button[value=rejeitar]")
    pg.wait_for_selector("dialog[open]")


def abrir_envio_simulado(pg):
    pg.click("button:has-text('Enviar às máquinas')")
    pg.wait_for_load_state("networkidle")


# (ficheiro, utilizador, caminho, largura, altura, página inteira, passo opcional)
# «página inteira» é True (a página toda), False (só o que se vê) ou um número: a página toda, cortada nessa altura em píxeis
ECRAS = [
    ("01-entrar", None, "/entrar", 1100, 700, False, None),
    ("02-painel-tecnico", "rmoreira", "/", 1280, 800, True, None),
    ("03-receitas", "rmoreira", "/receitas", 1280, 800, True, None),
    ("04-receita-detalhe", "rmoreira", "/receitas/1", 1280, 800, True, None),
    ("05-versao-aprovada", "rmoreira", "/versoes/2", 1280, 900, True, None),
    ("06-editor-versao", "rmoreira", "/versoes/7/editar", 1280, 900, True, None),
    ("07-editor-validacao", "rmoreira", "/versoes/7/editar", 1280, 900, True, erro_no_editor),
    ("08-comparar-versoes", "rmoreira", "/comparar?a=2&b=3", 1280, 800, True, None),
    ("09-versao-rejeitada", "rmoreira", "/versoes/5", 1280, 900, True, None),
    ("10-parametros", "rmoreira", "/parametros", 1280, 800, True, None),
    ("11-atribuicoes", "rmoreira", "/atribuicoes", 1280, 900, True, None),
    ("12-envio-simulado", "rmoreira", "/versoes/2", 1280, 900, 1545, abrir_envio_simulado),
    ("13-painel-aprovador", "cpinto", "/", 1280, 800, True, None),
    ("14-aprovacoes", "cpinto", "/aprovacoes", 1280, 700, True, None),
    ("15-decisao-versao", "cpinto", "/versoes/3", 1280, 900, True, None),
    ("16-confirmar-rejeicao", "cpinto", "/versoes/3", 1280, 900, False, pedir_confirmacao),
    ("17-lotes", "cpinto", "/lotes", 1280, 800, True, None),
    ("18-rastreabilidade-lote", "cpinto", "/lotes/L2610-001", 1280, 800, True, None),
    ("19-operador-maquinas", "tcosta", "/operador", 1180, 820, True, None),
    ("20-operador-receita", "tcosta", "/operador/maquina/2", 1180, 1100, 1200, None),
    ("21-operador-tablet", "tcosta", "/operador/maquina/2", 1024, 768, False, None),
    ("22-versao-telemovel", "rmoreira", "/versoes/2", 390, 844, False, None),
    ("23-auditoria", "admin", "/auditoria", 1280, 800, True, None),
    ("24-utilizadores", "admin", "/utilizadores", 1280, 700, True, None),
    ("25-maquinas", "admin", "/maquinas", 1280, 700, True, None),
]


def entrar(pagina, utilizador):
    pagina.goto(BASE + "/entrar")
    pagina.fill("#username", utilizador)
    pagina.fill("#password", SENHA)
    pagina.click("button[type=submit]")
    pagina.wait_for_load_state("networkidle")


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        # --lang e LANGUAGE fazem o Chrome escrever os campos de data em português (dd/mm/aaaa) em vez de mm/dd/yyyy
        navegador = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--lang=pt-PT"],
                                      env={**os.environ, "LANGUAGE": "pt-PT", "LANG": "pt_PT.UTF-8"})
        sessoes = {}
        for ficheiro, utilizador, caminho, largura, altura, inteira, passo in ECRAS:
            chave = utilizador or "anonimo"
            if chave not in sessoes:
                ctx = navegador.new_context(viewport={"width": largura, "height": altura}, locale="pt-PT",
                                            timezone_id="Europe/Lisbon")
                pg = ctx.new_page()
                if utilizador:
                    entrar(pg, utilizador)
                sessoes[chave] = (ctx, pg)
            ctx, pg = sessoes[chave]
            pg.set_viewport_size({"width": largura, "height": altura})
            pg.goto(BASE + caminho)
            pg.wait_for_load_state("networkidle")
            if passo:
                passo(pg)
            pg.evaluate("document.fonts.ready")
            destino = SAIDA / f"{ficheiro}.png"
            if isinstance(inteira, bool):
                pg.screenshot(path=str(destino), full_page=inteira)
            else:
                total = pg.evaluate("document.documentElement.scrollHeight")
                pg.screenshot(path=str(destino), full_page=True, clip={"x": 0, "y": 0, "width": largura, "height": min(total, inteira)})
            print("capturado", destino)
        navegador.close()


if __name__ == "__main__":
    main()
