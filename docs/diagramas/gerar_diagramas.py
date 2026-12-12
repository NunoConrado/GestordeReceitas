"""Gera os diagramas do relatório (SVG e PNG): casos de uso, processo, classes, base de dados e estados.

Uso:  python docs/diagramas/gerar_diagramas.py
Precisa do Graphviz (comandos dot e neato) e do rsvg-convert (para os PNG). Os casos de uso e os fluxos com pistas
são desenhados em svgkit.py; as classes, o modelo de dados e os estados são escritos em Graphviz por modelo_dot.py.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import modelo_dot  # noqa: E402
from svgkit import Pistas, diagrama_casos_de_uso  # noqa: E402

PASTA = Path(__file__).resolve().parent
SAIDA = PASTA / "saida"
SAIDA.mkdir(exist_ok=True)


def guardar_svg(nome, svg):
    (SAIDA / f"{nome}.svg").write_text(svg, encoding="utf-8")


def png(nome, largura=None):
    cmd = ["rsvg-convert", "-b", "white", "-d", "192", "-p", "192", str(SAIDA / f"{nome}.svg"), "-o", str(SAIDA / f"{nome}.png")]
    if largura:
        cmd[1:1] = ["-w", str(largura)]
    subprocess.run(cmd, check=True)


# ----------------------------------------------------------------- casos de uso

def casos_de_uso():
    tec, apr, adm, ope = "Técnico de Processo", "Aprovador (Qualidade)", "Administrador", "Operador"
    d1 = diagrama_casos_de_uso(
        "Casos de uso: receitas, versões e aprovação",
        [("UC03", "Gerir máquinas"), ("UC04", "Gerir parâmetros"), ("UC05", "Gerir receitas"),
         ("UC06", "Criar e editar versão"), ("UC07", "Submeter versão para aprovação"),
         ("UC08", "Aprovar ou rejeitar versão"), ("UC13", "Comparar versões"),
         ("UC09", "Tornar obsoleta uma versão"), ("UC10", "Atribuir e revogar versão a máquina")],
        {adm: dict(lado="e", y=90), tec: dict(lado="e", y=470, bus=True), apr: dict(lado="d", y=618)},
        [(adm, "UC03"),
         (tec, "UC03"), (tec, "UC04"), (tec, "UC05"), (tec, "UC06"), (tec, "UC07"), (tec, "UC13"), (tec, "UC09"), (tec, "UC10"),
         (apr, "UC08"), (apr, "UC13"), (apr, "UC09")],
        [("UC07", "UC06", "extend"), ("UC13", "UC08", "extend")])
    guardar_svg("casos-de-uso-1", d1.render())

    d2 = diagrama_casos_de_uso(
        "Casos de uso: acessos, produção e consulta",
        [("UC01", "Autenticar e gerir a própria conta"),
         ("UC11", "Consultar a receita vigente da máquina"), ("UC12", "Executar um lote"),
         ("UC02", "Gerir utilizadores"),
         ("UC14", "Consultar auditoria e rastreabilidade"), ("UC15", "Exportar em CSV e PDF")],
        {ope: dict(lado="e", y=220), adm: dict(lado="e", y=420), apr: dict(lado="d", y=420), tec: dict(lado="d", y=520)},
        [(ope, "UC11"), (ope, "UC12"),
         (adm, "UC02"), (adm, "UC14"), (adm, "UC15"),
         (apr, "UC14"), (apr, "UC15"), (tec, "UC14"), (tec, "UC15")],
        [("UC12", "UC11", "include"), ("UC15", "UC14", "extend")],
        notas=[("UC01", "Todos os perfis")])
    guardar_svg("casos-de-uso-2", d2.render())


# ---------------------------------------------------------------------- processo

def processo_aprovacao():
    p = Pistas("Processo: definir, aprovar e rejeitar uma versão", ["Técnico de Processo", "GesRec (sistema)", "Aprovador (Qualidade)"], 11,
               largura_pista=330, altura_linha=92)
    p.no("i", 0, 0, "Início", "inicio")
    p.no("t1", 0, 1, "Criar a receita\n(ou uma nova versão a partir de outra)", w=270)
    p.no("t2", 0, 2, "Definir os parâmetros:\nnominal, mínimo e máximo", w=270)
    p.no("s3", 1, 3, "Valores\nválidos?", "decisao", w=190, h=84)
    p.no("t4", 0, 4, "Submeter a versão\npara aprovação", w=270)
    p.no("s5", 1, 5, "Passar a «Em revisão» e bloquear\nos valores (precisa de 1 parâmetro)", "sistema", w=285)
    p.no("a6", 2, 6, "Rever os valores e, se quiser,\ncomparar com a versão anterior", w=285)
    p.no("a7", 2, 7, "Aprovar?", "decisao", w=170, h=80)
    p.no("s8", 1, 7, "Marcar como «Aprovada»\n(o aprovador não é o criador)", "sistema", w=285)
    p.no("a8", 2, 8, "Escrever o comentário\n(obrigatório para rejeitar)", w=285)
    p.no("s9", 1, 8, "Marcar como «Rejeitada»\ne guardar o comentário", "sistema", w=285)
    p.no("e10", 1, 9, "", "fim")
    p.no("e11", 0, 8, "", "fim")
    p.seta("i", "t1")
    p.seta("t1", "t2")
    p.seta("t2", "s3", "b", "l")
    p.seta("s3", "t2", "t", "r", via=[(p.nos["s3"]["x"], p.nos["t2"]["y"])], rotulo="Não: o ecrã mostra o erro", rx=8, ry=-12)
    p.seta("s3", "t4", "b", "r", via=[(p.nos["s3"]["x"], p.nos["t4"]["y"])], rotulo="Sim", rx=8, ry=12)
    p.seta("t4", "s5", "b", "l")
    p.seta("s5", "a6", "b", "l")
    p.seta("a6", "a7")
    p.seta("a7", "s8", "l", "r", rotulo="Sim", rx=-44, ry=-12, anchor="middle")
    p.seta("a7", "a8", "b", "t", rotulo="Não", rx=8, ry=4)
    p.seta("a8", "s9", "l", "r")
    p.seta("s9", "e10", "b", "t")
    p.seta("s8", "e11", "l", "t")
    # legendas dos fins
    s = p.s
    s.texto(p.nos["e10"]["x"], p.nos["e10"]["y"] + 40, "Rejeitada: o Técnico vê o comentário no\npainel e corrige numa nova versão\n(copiada desta)", tam=13.5, cor="#5b6a77")
    s.texto(p.nos["e11"]["x"], p.nos["e11"]["y"] + 40, "Aprovada: já pode ser atribuída\na máquinas (ver o outro processo)", tam=13.5, cor="#5b6a77")
    guardar_svg("processo-aprovacao", p.render())


def processo_producao():
    p = Pistas("Processo: atribuir, produzir e rastrear", ["Técnico de Processo", "GesRec (sistema)", "Operador", "Aprovador, Técnico, Admin."], 12,
               largura_pista=262, altura_linha=88)
    W = 232
    p.no("t1", 0, 0, "Atribuir a versão aprovada\na uma máquina ativa", w=W)
    p.no("s1", 1, 1, "Verificar e criar a atribuição:\nversão aprovada, máquina\nativa, sem outra igual aberta", "sistema", w=W, h=70)
    p.no("o2", 2, 2, "Escolher a máquina e\nler a receita vigente", w=W)
    p.no("o3", 2, 3, "Indicar o código do lote\ne iniciar", w=W)
    p.no("s4", 1, 4, "Pode\niniciar?", "decisao", w=170, h=84, dy=-8)
    p.no("s5", 1, 5, "Registar o lote «Em curso»", "sistema", w=W, dy=10)
    p.no("o6", 2, 6, "Produzir o lote com os\nvalores da receita", w=W)
    p.no("o7", 2, 7, "Concluir (com a quantidade)\nou interromper (com motivo)", w=W)
    p.no("s8", 1, 8, "Fechar o lote: já não\nse pode alterar", "sistema", w=W)
    p.no("a9", 3, 9, "Consultar a rastreabilidade:\nmáquina, versão, valores\ne aprovação", w=W, h=70)
    p.no("e10", 3, 10, "", "fim")
    p.no("i2", 0, 8, "Mais tarde", "inicio")
    p.no("t10", 0, 9, "Tornar obsoleta a versão\n(com motivo)", w=W)
    p.no("s11", 1, 10, "Passar a «Obsoleta» e terminar\nas atribuições em aberto", "sistema", w=W)
    p.no("e11", 1, 11, "", "fim")
    p.seta("t1", "s1", "b", "l")
    p.seta("s1", "o2", "b", "l")
    p.seta("o2", "o3")
    p.seta("o3", "s4", "l", "t")
    p.seta("s4", "o3", "r", "b", rotulo="Não: o sistema diz porquê\n(máquina ocupada, inativa\nou código repetido)", rx=-40, ry=36, anchor="middle")
    p.seta("s4", "s5", "b", "t", rotulo="Sim", rx=8, ry=17)
    p.seta("s5", "o6", "b", "l")
    p.seta("o6", "o7")
    p.seta("o7", "s8", "b", "r")
    p.seta("s8", "a9", "b", "l")
    p.seta("a9", "e10")
    p.seta("i2", "t10")
    p.seta("t10", "s11", "b", "l")
    p.seta("s11", "e11")
    guardar_svg("processo-producao", p.render())


def modelos():
    """Classes, modelo de dados e estados: escreve o .dot, desenha o SVG com o Graphviz e converte para PNG."""
    trabalhos = (("classes", modelo_dot.dot_classes, "neato"), ("er", modelo_dot.dot_er, "neato"),
                 ("estados-versao", modelo_dot.dot_estados_versao, "dot"),
                 ("estados-lote-atribuicao", modelo_dot.dot_estados_lote_atribuicao, "dot"))
    for nome, escrever, motor in trabalhos:
        fonte = SAIDA / f"{nome}.dot"
        fonte.write_text(escrever(), encoding="utf-8")
        subprocess.run([motor, "-Tsvg", str(fonte), "-o", str(SAIDA / f"{nome}.svg")], check=True)
        png(nome)
        print("ok", nome)


if __name__ == "__main__":
    casos_de_uso()
    processo_aprovacao()
    processo_producao()
    for nome in ("casos-de-uso-1", "casos-de-uso-2", "processo-aprovacao", "processo-producao"):
        png(nome)
        print("ok", nome)
    modelos()
