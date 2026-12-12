"""Tira as capturas de ecrã da aplicação em funcionamento, com dados de demonstração.

Uso (com a aplicação a correr em http://127.0.0.1:5000 e o Chrome instalado):
    python scripts/capturar_ecras.py [pasta_de_saida]

Escreve ficheiros PNG numerados. Serve para o relatório e para quem quiser ver os ecrãs sem instalar nada.
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.environ.get("GESREC_URL", "http://127.0.0.1:5000")
CHROME = os.environ.get("CHROME_PATH", "/usr/bin/google-chrome")
SENHA = "GesRec2026!"
SAIDA = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/capturas")

# (ficheiro, utilizador, caminho, largura, altura, página inteira)
ECRAS = [
    ("01-entrar", None, "/entrar", 1100, 700, False),
    ("02-painel-tecnico", "rmoreira", "/", 1280, 800, True),
    ("03-receitas", "rmoreira", "/receitas", 1280, 800, True),
    ("04-versao-aprovada", "rmoreira", "/versoes/2", 1280, 900, True),
    ("05-editor-versao", "rmoreira", "/versoes/7/editar", 1280, 900, True),
    ("06-comparar-versoes", "rmoreira", "/comparar?a=2&b=3", 1280, 800, True),
    ("07-painel-aprovador", "cpinto", "/", 1280, 800, True),
    ("08-decisao-versao", "cpinto", "/versoes/3", 1280, 900, True),
    ("09-atribuicoes", "rmoreira", "/atribuicoes", 1280, 900, True),
    ("10-operador-maquinas", "tcosta", "/operador", 1180, 820, True),
    ("11-operador-receita", "tcosta", "/operador/maquina/2", 1180, 1100, True),
    ("12-rastreabilidade-lote", "cpinto", "/lotes/L2610-001", 1280, 800, True),
    ("13-auditoria", "admin", "/auditoria", 1280, 800, True),
    ("14-utilizadores", "admin", "/utilizadores", 1280, 700, True),
    ("15-maquinas", "admin", "/maquinas", 1280, 700, True),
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
        navegador = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        sessoes = {}
        for ficheiro, utilizador, caminho, largura, altura, inteira in ECRAS:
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
            pg.evaluate("document.fonts.ready")
            destino = SAIDA / f"{ficheiro}.png"
            pg.screenshot(path=str(destino), full_page=inteira)
            print("capturado", destino)
        navegador.close()


if __name__ == "__main__":
    main()
