"""Peças para desenhar diagramas em SVG: casos de uso e fluxos com pistas. Sem dependências."""
import math

FONTE = "Carlito, Calibri, 'Liberation Sans', Arial, sans-serif"
TINTA = "#1d2a35"
SUAVE = "#5b6a77"
AZUL = "#1f3f8f"
AZUL_CLARO = "#e7edfa"
CINZA = "#f2f4f6"
LINHA = "#56626c"


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self, largura, altura, titulo=""):
        self.w, self.h, self.titulo, self.partes = largura, altura, titulo, []

    def add(self, s):
        self.partes.append(s)

    def retangulo(self, x, y, w, h, fill="#fff", stroke=LINHA, sw=1.5, rx=0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def elipse(self, cx, cy, rx, ry, fill=AZUL_CLARO, stroke=AZUL, sw=1.6):
        self.add(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def circulo(self, cx, cy, r, fill="#fff", stroke=LINHA, sw=1.6):
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def losango(self, cx, cy, w, h, fill="#fff7e0", stroke="#8a5a00", sw=1.6):
        pts = f"{cx:.1f},{cy - h / 2:.1f} {cx + w / 2:.1f},{cy:.1f} {cx:.1f},{cy + h / 2:.1f} {cx - w / 2:.1f},{cy:.1f}"
        self.add(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def linha(self, pontos, seta=None, dash=None, stroke=LINHA, sw=1.5):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#{seta})"' if seta else ""
        self.add(f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="{sw}"{d}{m}/>')

    def texto(self, x, y, linhas, tam=14, anchor="middle", peso="normal", cor=TINTA, alt=None, estilo=""):
        if isinstance(linhas, str):
            linhas = linhas.split("\n")
        alt = alt or tam * 1.22
        y0 = y - alt * (len(linhas) - 1) / 2
        tspans = "".join(f'<tspan x="{x:.1f}" y="{y0 + i * alt:.1f}">{esc(t)}</tspan>' for i, t in enumerate(linhas))
        self.add(f'<text font-size="{tam}" text-anchor="{anchor}" dominant-baseline="central" font-weight="{peso}" fill="{cor}"{estilo}>{tspans}</text>')

    def ator(self, x, y, nome, cor=TINTA):
        """Figura de pauzinhos com o centro da cabeça em (x, y)."""
        s = self
        s.circulo(x, y, 10, fill="#fff", stroke=cor, sw=1.8)
        s.linha([(x, y + 10), (x, y + 40)], stroke=cor, sw=1.8)
        s.linha([(x - 16, y + 20), (x + 16, y + 20)], stroke=cor, sw=1.8)
        s.linha([(x, y + 40), (x - 14, y + 62)], stroke=cor, sw=1.8)
        s.linha([(x, y + 40), (x + 14, y + 62)], stroke=cor, sw=1.8)
        s.texto(x, y + 80, nome, tam=14.5, peso="600", cor=cor)

    def render(self):
        defs = f"""<defs>
<marker id="seta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M1,1 L9,5 L1,9" fill="none" stroke="{LINHA}" stroke-width="1.6"/></marker>
<marker id="setaAzul" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M1,1 L9,5 L1,9" fill="none" stroke="{AZUL}" stroke-width="1.6"/></marker>
<marker id="cheia" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{LINHA}"/></marker>
<marker id="triangulo" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="12" markerHeight="12" orient="auto-start-reverse"><path d="M1,1 L11,6 L1,11 z" fill="#fff" stroke="{LINHA}" stroke-width="1.5"/></marker>
</defs>"""
        t = f"<title>{esc(self.titulo)}</title>" if self.titulo else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
                f'font-family="{FONTE}">{t}<rect width="100%" height="100%" fill="#fff"/>{defs}' + "".join(self.partes) + "</svg>")


def ponto_na_elipse(cx, cy, rx, ry, px, py):
    """Ponto da fronteira da elipse na direção de (px, py)."""
    dx, dy = px - cx, py - cy
    k = math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2) or 1
    return cx + dx / k, cy + dy / k


# ------------------------------------------------------------ casos de uso

def diagrama_casos_de_uso(titulo, casos, atores, associacoes, relacoes, notas=(), largura=1000, passo=88, topo=70, rx=215, ry=31):
    """
    casos: lista de (id, texto) por ordem, de cima para baixo, numa única coluna central.
    atores: dict nome -> dict(lado='e'|'d', y=centro_vertical, bus=None|True)
            Com bus=True, as ligações saem de uma barra vertical (para quem tem muitas ligações).
    associacoes: lista de (ator, id_caso)
    relacoes: lista de (origem, destino, 'extend'|'include')
    notas: lista de (id_caso, texto): nota ligada a um caso de uso, do lado direito.
    """
    n = len(casos)
    altura = topo + passo * (n - 1) + 130
    s = Svg(largura, altura, titulo)
    cx = largura / 2
    s.retangulo(cx - rx - 38, 24, 2 * rx + 76, altura - 48, fill=CINZA, stroke="#9aa5ae", sw=1.4, rx=10, dash="6 4")
    s.texto(cx - rx - 22, 46, "GesRec", tam=16, anchor="start", peso="700", cor=SUAVE)
    pos = {uid: (cx, topo + 20 + i * passo) for i, (uid, _) in enumerate(casos)}

    # relações «extend» e «include»
    for origem, destino, tipo in relacoes:
        (x1, y1), (x2, y2) = pos[origem], pos[destino]
        sentido = 1 if y2 > y1 else -1
        a, b = (x1, y1 + sentido * ry), (x2, y2 - sentido * ry)
        s.linha([a, b], seta="seta", dash="6 4")
        s.texto(x1 + 10, (a[1] + b[1]) / 2, f"«{tipo}»", tam=13, anchor="start", cor=SUAVE, estilo=' font-style="italic"')

    # ranhuras de ligação: vários atores no mesmo lado de um caso de uso ficam em alturas diferentes
    ranhuras = {}
    for ator, uid in associacoes:
        lado = atores[ator]["lado"]
        ranhuras.setdefault((uid, lado), []).append(ator)

    def desvio(ator, uid):
        lado = atores[ator]["lado"]
        grupo = ranhuras[(uid, lado)]
        k = len(grupo)
        return (grupo.index(ator) - (k - 1) / 2) * 12

    # barras verticais por ator (quando pedido) e linhas simples nos outros casos
    for nome, a in atores.items():
        lado, ay = a["lado"], a["y"]
        ax = 95 if lado == "e" else largura - 95
        alvos = [uid for (at, uid) in associacoes if at == nome]
        if a.get("bus"):
            bx = ax + (80 if lado == "e" else -80)
            ys = [pos[u][1] + desvio(nome, u) for u in alvos]
            topo_b, base_b = min(ys + [ay]), max(ys + [ay])
            s.linha([(bx, topo_b), (bx, base_b)], sw=1.3)
            s.linha([(ax + (18 if lado == "e" else -18), ay), (bx, ay)], sw=1.3)
            for u in alvos:
                ux, uy = pos[u]
                d = desvio(nome, u)
                ex = ux + (-1 if lado == "e" else 1) * rx * math.sqrt(max(0.0, 1 - (d / ry) ** 2))
                s.linha([(bx, uy + d), (ex, uy + d)], sw=1.3)
        else:
            for u in alvos:
                ux, uy = pos[u]
                d = desvio(nome, u)
                ponto = ponto_na_elipse(ux, uy + d, rx, ry, ax, ay)
                s.linha([(ax + (18 if lado == "e" else -18), ay), ponto], sw=1.3)

    for uid, texto in casos:
        x, y = pos[uid]
        s.elipse(x, y, rx, ry)
        linhas = texto.split("\n")
        s.texto(x, y, [f"{uid}: {linhas[0]}"] + linhas[1:], tam=15, peso="500")

    for uid, texto in notas:
        x, y = pos[uid]
        nx, nw, nh = largura - 175, 140, 46
        s.linha([(x + rx, y), (nx, y)], dash="3 3", sw=1.2)
        s.add(f'<path d="M{nx},{y - nh / 2} h{nw - 14} l14,14 v{nh - 14} h{-nw} z" fill="#fffbe6" stroke="#8a7a30" stroke-width="1.3"/>')
        s.add(f'<path d="M{nx + nw - 14},{y - nh / 2} v14 h14" fill="none" stroke="#8a7a30" stroke-width="1.3"/>')
        s.texto(nx + nw / 2 - 4, y + 3, texto, tam=14)

    for nome, a in atores.items():
        ax = 95 if a["lado"] == "e" else largura - 95
        s.ator(ax, a["y"] - 15, nome)
    return s


# ------------------------------------------------------------ pistas (swimlanes)

class Pistas:
    """Fluxo com pistas na vertical: cada pista é uma coluna e o tempo corre de cima para baixo."""

    def __init__(self, titulo, pistas, linhas, largura_pista=300, altura_linha=96, topo=64, margem=20):
        self.titulo, self.pistas, self.nlinhas = titulo, pistas, linhas
        self.lp, self.al, self.topo, self.m = largura_pista, altura_linha, topo, margem
        self.w = margem * 2 + largura_pista * len(pistas)
        self.h = topo + altura_linha * linhas + margem
        self.nos = {}
        self.s = Svg(self.w, self.h, titulo)
        self._cabecalhos()

    def _cabecalhos(self):
        s = self.s
        for i, nome in enumerate(self.pistas):
            x = self.m + i * self.lp
            s.retangulo(x, 12, self.lp, self.h - 12 - self.m + 8, fill="#fbfcfd" if i % 2 == 0 else "#f3f6f9", stroke="#aab4bd", sw=1.2)
            s.retangulo(x, 12, self.lp, 38, fill="#dfe7f7", stroke="#aab4bd", sw=1.2)
            s.texto(x + self.lp / 2, 31, nome, tam=16, peso="700", cor=AZUL)

    def centro(self, pista, linha, dx=0, dy=0):
        return self.m + pista * self.lp + self.lp / 2 + dx, self.topo + linha * self.al + self.al / 2 + dy

    def no(self, nid, pista, linha, texto, tipo="tarefa", dx=0, w=None, h=None, dy=0):
        x, y = self.centro(pista, linha, dx, dy)
        if tipo == "tarefa":
            w, h = w or 220, h or 60
            self.s.retangulo(x - w / 2, y - h / 2, w, h, fill="#fff", stroke=AZUL, sw=1.6, rx=8)
            self.s.texto(x, y, texto, tam=14.5)
        elif tipo == "decisao":
            w, h = w or 190, h or 92
            self.s.losango(x, y, w, h)
            self.s.texto(x, y, texto, tam=14)
        elif tipo == "inicio":
            w, h = 28, 28
            self.s.circulo(x, y, 13, fill="#1d2a35", stroke="#1d2a35")
            if texto:
                self.s.texto(x + 24, y, texto, tam=13, anchor="start", cor=SUAVE)
        elif tipo == "fim":
            w, h = 28, 28
            self.s.circulo(x, y, 14, fill="#fff", stroke="#1d2a35", sw=2)
            self.s.circulo(x, y, 8, fill="#1d2a35", stroke="#1d2a35")
            if texto:
                self.s.texto(x + 26, y, texto, tam=13, anchor="start", cor=SUAVE)
        elif tipo == "sistema":
            w, h = w or 230, h or 60
            self.s.retangulo(x - w / 2, y - h / 2, w, h, fill="#eef7f0", stroke="#1e7a46", sw=1.6, rx=8)
            self.s.texto(x, y, texto, tam=14.5)
        self.nos[nid] = dict(x=x, y=y, w=w, h=h, tipo=tipo)
        return nid

    def lado(self, nid, onde):
        n = self.nos[nid]
        if onde == "t":
            return n["x"], n["y"] - n["h"] / 2
        if onde == "b":
            return n["x"], n["y"] + n["h"] / 2
        if onde == "l":
            return n["x"] - n["w"] / 2, n["y"]
        return n["x"] + n["w"] / 2, n["y"]

    def seta(self, de, para, de_lado="b", para_lado="t", via=None, rotulo=None, rx=6, ry=-8, dash=None, anchor="start"):
        a, b = self.lado(de, de_lado), self.lado(para, para_lado)
        if via is None:
            if de_lado in "bt" and para_lado in "bt":
                pts = [a, (a[0], (a[1] + b[1]) / 2), (b[0], (a[1] + b[1]) / 2), b] if abs(a[0] - b[0]) > 1 else [a, b]
            elif de_lado in "bt" and para_lado in "lr":
                pts = [a, (a[0], b[1]), b]
            elif de_lado in "lr" and para_lado in "bt":
                pts = [a, (b[0], a[1]), b]
            else:
                pts = [a, ((a[0] + b[0]) / 2, a[1]), ((a[0] + b[0]) / 2, b[1]), b] if abs(a[1] - b[1]) > 1 else [a, b]
        else:
            pts = [a] + via + [b]
        self.s.linha(pts, seta="seta", dash=dash)
        if rotulo:
            px, py = pts[1] if len(pts) > 2 else pts[0]
            self.s.texto(px + rx, py + ry, rotulo, tam=13, anchor=anchor, cor=SUAVE, estilo=' font-style="italic"')

    def render(self):
        return self.s.render()
