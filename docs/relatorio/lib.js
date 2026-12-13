// Ajudantes para escrever o relatório com a biblioteca docx: títulos numerados, tabelas, figuras, código,
// listas, referências cruzadas (Figura N, Tabela N, secção N.M) e o índice.
const fs = require("fs");
const path = require("path");
const D = require("docx");
const {
  Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, HeadingLevel, AlignmentType, WidthType, ShadingType,
  BorderStyle, LevelFormat, PageOrientation, PageBreak, Header, Footer, PageNumber, TabStopType, VerticalAlign,
  Bookmark, SectionType,
} = D;

const AZUL = "1F3F8F", AZUL_CLARO = "E6EDFA", AZUL_MUITO_CLARO = "F2F6FD", TINTA = "1D2A35", SUAVE = "5B6A77",
  LINHA = "B8C2CC", VERDE_CLARO = "EEF3DD", CINZA_CLARO = "F3F5F7", AMBAR = "B45F00";
const FONTE = "Calibri", MONO = "Consolas";
// O LibreOffice trata "line" sem "lineRule" como altura exata; com "auto" o espaçamento é proporcional (como no Word)
const LR = D.LineRuleType.AUTO;

// A4 em vinte avos de ponto (DXA)
const A4 = { w: 11906, h: 16838 };
const RETRATO = { margens: { top: 1304, bottom: 1247, left: 1247, right: 1247 } };
RETRATO.larg = A4.w - RETRATO.margens.left - RETRATO.margens.right; // 9412
RETRATO.alt = A4.h - RETRATO.margens.top - RETRATO.margens.bottom;
const PAISAGEM = { margens: { top: 1134, bottom: 1021, left: 1021, right: 1021 } };
PAISAGEM.larg = A4.h - PAISAGEM.margens.left - PAISAGEM.margens.right; // 14796
PAISAGEM.alt = A4.w - PAISAGEM.margens.top - PAISAGEM.margens.bottom;
const PX_POR_DXA = 96 / 1440;

// Tabela de conteúdos: a tabulação do número da página acompanha a largura útil
D.TableOfContents.prototype.getTabStopsForLevel = function () {
  return [{ type: "right", position: RETRATO.larg, leader: "dot" }];
};

function tamanhoPng(ficheiro) {
  const b = fs.readFileSync(ficheiro);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), dados: b };
}

class Contexto {
  constructor(refsAnteriores = {}, opcoes = {}) {
    this.refs = {}; // o que esta passagem regista
    this.antes = refsAnteriores; // o que a passagem anterior registou
    this.cabecalhos = []; // {nivel, titulo, num, marca}
    this.n = [0, 0, 0];
    this.figN = 0;
    this.tabN = 0;
    this.listas = [];
    this.por_resolver = new Set();
    this.orient = RETRATO;
    this.raiz = opcoes.raiz || __dirname;
    this.marcaN = 0;
  }

  // ---------------------------------------------------------------- texto com marcação simples
  // **negrito**, `código`, *itálico*, {fig:id}, {tab:id}, {sec:id}
  resolver(texto) {
    return texto.replace(/\{(fig|tab|sec):([\w-]+)\}/g, (m, tipo, id) => {
      const chave = `${tipo}:${id}`;
      const v = this.antes[chave];
      if (v === undefined) { this.por_resolver.add(chave); return "?"; }
      return tipo === "sec" ? v : v;
    });
  }

  // emTabela: nas células, os identificadores compridos só podem partir depois de um «_» (espaço de largura zero)
  // O código em linha (`assim`) também é reconhecido dentro do negrito (**`assim`: com texto**).
  runs(texto, base = {}, emTabela = false) {
    texto = this.resolver(String(texto));
    const codigo = (s, b) => new TextRun({
      ...b, text: emTabela && s.length > 14 ? s.slice(1, -1).replace(/_(?=[A-Za-z0-9])/g, "_\u200b") : s.slice(1, -1),
      font: MONO, size: Math.max(16, (b.size || 22) - 2), color: b.color || "7A2E00",
    });
    const ehCodigo = (s) => s.startsWith("`") && s.endsWith("`") && s.length > 2;
    const partes = texto.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)/g).filter((s) => s !== "");
    return partes.flatMap((s) => {
      if (s.startsWith("**") && s.endsWith("**") && s.length > 4)
        return s.slice(2, -2).split(/(`[^`]+`)/g).filter((x) => x !== "")
          .map((x) => (ehCodigo(x) ? codigo(x, { ...base, bold: true }) : new TextRun({ ...base, text: x, bold: true })));
      if (ehCodigo(s)) return [codigo(s, base)];
      if (s.startsWith("*") && s.endsWith("*") && s.length > 2) return [new TextRun({ ...base, text: s.slice(1, -1), italics: true })];
      return [new TextRun({ ...base, text: s })];
    });
  }

  // ---------------------------------------------------------------- títulos
  titulo(nivel, texto, opc = {}) {
    this.n[nivel - 1] += 1;
    for (let i = nivel; i < 3; i++) this.n[i] = 0;
    const num = this.n.slice(0, nivel).join(".");
    const marca = `_Sec${++this.marcaN}`;
    if (opc.id) this.refs[`sec:${opc.id}`] = num;
    this.cabecalhos.push({ nivel, titulo: texto, num, marca });
    const nivelDocx = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3][nivel - 1];
    return new Paragraph({
      heading: nivelDocx, pageBreakBefore: nivel === 1 && !opc.semQuebra, keepNext: true,
      children: [new Bookmark({ id: marca, children: [new TextRun({ text: `${num}  ${texto}` })] })],
    });
  }
  h1(t, o) { return this.titulo(1, t, o); }
  h2(t, o) { return this.titulo(2, t, o); }
  h3(t, o) { return this.titulo(3, t, o); }

  // ---------------------------------------------------------------- parágrafos
  p(texto, opc = {}) {
    return new Paragraph({
      alignment: opc.alinhar || AlignmentType.LEFT, keepNext: !!opc.manter,
      spacing: { before: opc.antes || 0, after: opc.depois === undefined ? 120 : opc.depois, line: opc.linha || 264, lineRule: LR },
      indent: opc.recuo ? { left: opc.recuo } : undefined,
      children: this.runs(texto, { size: opc.tam || 22, color: opc.cor, bold: opc.negrito, italics: opc.italico }),
    });
  }

  quebra() { return new Paragraph({ children: [new PageBreak()] }); }

  espaco(depois = 120) { return new Paragraph({ spacing: { before: 0, after: depois }, children: [] }); }

  _lista(ref, itens, tam) {
    return itens.map((t, i) => new Paragraph({
      numbering: { reference: ref, level: 0 }, keepNext: false,
      spacing: { before: 0, after: i === itens.length - 1 ? 120 : 50, line: 259, lineRule: LR },
      children: this.runs(t, { size: tam || 22 }),
    }));
  }
  pontos(itens, tam) { return this._lista("pontos", itens, tam); }
  numerada(itens, tam) {
    const ref = `num${this.listas.length + 1}`;
    this.listas.push(ref);
    return this._lista(ref, itens, tam);
  }

  // ---------------------------------------------------------------- legendas, figuras
  legendaTabela(id, texto) {
    this.tabN += 1;
    if (id) this.refs[`tab:${id}`] = `Tabela ${this.tabN}`;
    return new Paragraph({
      keepNext: true, spacing: { before: 160, after: 80 },
      children: [new TextRun({ text: `Tabela ${this.tabN}. `, bold: true, size: 20, color: AZUL }), ...this.runs(texto, { size: 20, color: SUAVE })],
    });
  }

  figura(ficheiro, opc = {}) {
    const caminho = path.isAbsolute(ficheiro) ? ficheiro : path.join(this.raiz, "..", "..", ficheiro);
    const { w, h, dados } = tamanhoPng(caminho);
    const maxW = opc.larguraPx || Math.round(this.orient.larg * PX_POR_DXA);
    const maxH = opc.alturaPx || Math.round(this.orient.alt * PX_POR_DXA * 0.86);
    const k = Math.min(maxW / w, maxH / h);
    const wp = Math.round(w * k), hp = Math.round(h * k);
    this.figN += 1;
    if (opc.id) this.refs[`fig:${opc.id}`] = `Figura ${this.figN}`;
    const partes = [
      new Paragraph({
        alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 80, after: 60 },
        children: [new ImageRun({ type: "png", data: dados, transformation: { width: wp, height: hp },
          altText: { title: opc.legenda || "figura", description: opc.alt || opc.legenda || "figura", name: path.basename(caminho) } })],
      }),
      new Paragraph({
        alignment: AlignmentType.CENTER, spacing: { before: 0, after: 160 },
        children: [new TextRun({ text: `Figura ${this.figN}. `, bold: true, size: 20, color: AZUL }), ...this.runs(opc.legenda || "", { size: 20, color: SUAVE })],
      }),
    ];
    return partes;
  }

  // ---------------------------------------------------------------- código
  codigo(texto, opc = {}) {
    const linhas = texto.replace(/\s+$/, "").split("\n");
    const tam = opc.tam || 16;
    return linhas.map((l, i) => new Paragraph({
      keepLines: true, keepNext: i < Math.min(linhas.length - 1, opc.manter || 2),
      shading: { type: ShadingType.CLEAR, fill: CINZA_CLARO },
      border: { left: { style: BorderStyle.SINGLE, size: 18, color: AZUL, space: 6 } },
      indent: { left: 140 },
      spacing: { before: i === 0 ? 60 : 0, after: i === linhas.length - 1 ? 140 : 0, line: 240, lineRule: LR },
      children: [new TextRun({ text: l === "" ? " " : l, font: MONO, size: tam, color: TINTA })],
    }));
  }

  // ---------------------------------------------------------------- caixa de nota
  nota(texto, opc = {}) {
    const larg = this.orient.larg;
    const sem = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
    const cor = opc.cor || AZUL;
    const paragrafos = (Array.isArray(texto) ? texto : [texto]).map((t, i, a) => new Paragraph({
      spacing: { before: 0, after: i === a.length - 1 ? 0 : 80, line: 259, lineRule: LR },
      children: [...(i === 0 && opc.titulo ? [new TextRun({ text: opc.titulo + " ", bold: true, size: 21, color: cor })] : []), ...this.runs(t, { size: 21 })],
    }));
    return [new Table({
      width: { size: larg, type: WidthType.DXA }, columnWidths: [larg],
      rows: [new TableRow({ cantSplit: true, children: [new TableCell({
        width: { size: larg, type: WidthType.DXA },
        margins: { top: 100, bottom: 100, left: 180, right: 140 },
        shading: { type: ShadingType.CLEAR, fill: opc.fundo || AZUL_MUITO_CLARO },
        borders: { top: sem, bottom: sem, right: sem, left: { style: BorderStyle.SINGLE, size: 24, color: cor } },
        children: paragrafos,
      })] })],
    }), this.espaco(140)];
  }

  // ---------------------------------------------------------------- tabelas
  // cab: títulos das colunas; linhas: matriz de células (texto, lista de textos ou {t, fundo, alinhar, negrito, span})
  tabela({ cab, linhas, larg, fonte = 19, alinhar = [], zebra = true, id, legenda, cabFonte, semCab = false, primeiraColunaNegrito = false, largura, juntar }) {
    if (juntar === undefined) juntar = linhas.length <= 10; // as tabelas pequenas não se dividem por duas páginas
    const total = largura || this.orient.larg;
    const soma = larg.reduce((a, b) => a + b, 0);
    let cols = larg.map((x) => Math.floor((x / soma) * total));
    cols[cols.length - 1] += total - cols.reduce((a, b) => a + b, 0);
    const fino = { style: BorderStyle.SINGLE, size: 4, color: LINHA };
    const bordas = { top: fino, bottom: fino, left: fino, right: fino };
    const alinhamento = (a) => ({ centro: AlignmentType.CENTER, direita: AlignmentType.RIGHT }[a] || AlignmentType.LEFT);

    const celula = (c, j, ehCab, zebraLinha, manter) => {
      let cfg = typeof c === "object" && c !== null && !Array.isArray(c) ? c : { t: c };
      const temLista = !!(cfg.numerada || cfg.pontos);
      const textos = cfg.t === undefined && temLista ? [] : Array.isArray(cfg.t) ? cfg.t : [cfg.t === undefined || cfg.t === null ? "" : cfg.t];
      const span = cfg.span || 1;
      let largura = cols.slice(j, j + span).reduce((a, b) => a + b, 0);
      const base = ehCab ? { size: cabFonte || fonte, bold: true, color: "FFFFFF" }
        : { size: fonte, bold: cfg.negrito || (primeiraColunaNegrito && j === 0), color: cfg.cor };
      const paragrafosTexto = textos.map((t, k) => new Paragraph({
        alignment: alinhamento(cfg.alinhar || alinhar[j]), keepNext: manter,
        spacing: { before: 0, after: k === textos.length - 1 && !temLista ? 0 : 50, line: 250, lineRule: LR },
        children: this.runs(String(t), base, true),
      }));
      let paragrafosLista = [];
      if (temLista) {
        const itens = cfg.numerada || cfg.pontos;
        let ref = "pontosCelula";
        if (cfg.numerada) { ref = `num${this.listas.length + 1}c`; this.listas.push(ref); }
        paragrafosLista = itens.map((it, k) => new Paragraph({
          numbering: { reference: ref, level: 0 }, keepNext: manter,
          spacing: { before: 0, after: k === itens.length - 1 ? 0 : 40, line: 250, lineRule: LR },
          children: this.runs(String(it), base, true),
        }));
      }
      return new TableCell({
        width: { size: largura, type: WidthType.DXA }, columnSpan: span > 1 ? span : undefined, borders: bordas,
        verticalAlign: VerticalAlign.TOP,
        margins: { top: 50, bottom: 50, left: 90, right: 90 },
        shading: ehCab ? { type: ShadingType.CLEAR, fill: AZUL } : cfg.fundo ? { type: ShadingType.CLEAR, fill: cfg.fundo } : zebraLinha ? { type: ShadingType.CLEAR, fill: AZUL_MUITO_CLARO } : undefined,
        children: [...paragrafosTexto, ...paragrafosLista],
      });
    };

    const linhasDocx = [];
    if (!semCab) linhasDocx.push(new TableRow({ tableHeader: true, cantSplit: true, children: cab.map((c, j) => celula(c, j, true, false, juntar)) }));
    linhas.forEach((l, i) => {
      const cels = [];
      let j = 0;
      const manter = juntar && i < linhas.length - 1;
      l.forEach((c) => {
        cels.push(celula(c, j, false, zebra && i % 2 === 1, manter));
        j += (c && typeof c === "object" && !Array.isArray(c) && c.span) || 1;
      });
      linhasDocx.push(new TableRow({ cantSplit: true, children: cels }));
    });
    const tab = new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: cols, rows: linhasDocx });
    const partes = [];
    if (legenda) partes.push(this.legendaTabela(id, legenda));
    partes.push(tab, this.espaco(160));
    return partes;
  }

  // ---------------------------------------------------------------- orientação
  // Devolve um marcador que o montador transforma numa secção em paisagem.
  paisagem(construir) {
    const anterior = this.orient;
    this.orient = PAISAGEM;
    const filhos = construir();
    this.orient = anterior;
    return { __paisagem: true, filhos: filhos.flat(Infinity) };
  }

  // ---------------------------------------------------------------- numeração
  configNumeracao() {
    const config = [{
      reference: "pontos",
      levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 400, hanging: 240 } }, run: { color: AZUL } } }],
    }];
    config.push({
      reference: "pontosCelula",
      levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 260, hanging: 200 } }, run: { color: AZUL } } }],
    });
    for (const ref of this.listas) {
      const emCelula = ref.endsWith("c");
      config.push({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: emCelula ? { left: 300, hanging: 300 } : { left: 440, hanging: 320 } }, run: { color: AZUL, bold: true } } }] });
    }
    return config;
  }
}

// ---------------------------------------------------------------------- estilos
function estilos() {
  const cab = (id, nome, tam, antes, depois, cor = AZUL) => ({
    id, name: nome, basedOn: "Normal", next: "Normal", quickFormat: true,
    run: { font: FONTE, size: tam, bold: true, color: cor },
    paragraph: { spacing: { before: antes, after: depois, line: 252, lineRule: LR }, keepNext: true, keepLines: true,
      outlineLevel: { Heading1: 0, Heading2: 1, Heading3: 2 }[id] },
  });
  return {
    default: { document: { run: { font: FONTE, size: 22, color: TINTA }, paragraph: { spacing: { line: 264, lineRule: LR } } } },
    paragraphStyles: [
      { ...cab("Heading1", "Heading 1", 38, 0, 240), paragraph: { spacing: { before: 0, after: 240, line: 252, lineRule: LR }, keepNext: true, keepLines: true, outlineLevel: 0,
        border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: AZUL, space: 6 } } } },
      cab("Heading2", "Heading 2", 28, 300, 120),
      cab("Heading3", "Heading 3", 23, 220, 80, TINTA),
      { id: "TOC1", name: "toc 1", basedOn: "Normal", next: "Normal", run: { size: 22, bold: true, color: TINTA },
        paragraph: { spacing: { before: 120, after: 40 } } },
      { id: "TOC2", name: "toc 2", basedOn: "Normal", next: "Normal", run: { size: 21, color: TINTA },
        paragraph: { spacing: { before: 0, after: 20 }, indent: { left: 360 } } },
      { id: "TituloIndice", name: "Titulo do indice", basedOn: "Normal", next: "Normal",
        run: { font: FONTE, size: 38, bold: true, color: AZUL },
        paragraph: { spacing: { before: 0, after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: AZUL, space: 6 } } } },
    ],
  };
}

function cabecalhoRodape(orient, textoCab, textoRodape) {
  const cab = new Header({ children: [new Paragraph({
    alignment: AlignmentType.RIGHT, spacing: { after: 0 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: LINHA, space: 4 } },
    children: [new TextRun({ text: textoCab, size: 17, color: SUAVE })],
  })] });
  const rod = new Footer({ children: [new Paragraph({
    spacing: { before: 0, after: 0 }, tabStops: [{ type: TabStopType.RIGHT, position: orient.larg }],
    border: { top: { style: BorderStyle.SINGLE, size: 4, color: LINHA, space: 4 } },
    children: [new TextRun({ text: textoRodape, size: 17, color: SUAVE }), new TextRun({ text: "\t", size: 17 }),
      new TextRun({ text: "Página ", size: 17, color: SUAVE }), new TextRun({ children: [PageNumber.CURRENT], size: 17, color: SUAVE })],
  })] });
  return { cab, rod };
}

function propriedadesSecao(orient, paisagem, primeira = false) {
  return {
    page: {
      size: { width: A4.w, height: A4.h, orientation: paisagem ? PageOrientation.LANDSCAPE : PageOrientation.PORTRAIT },
      margin: { ...orient.margens, header: 567, footer: 510 },
    },
    type: primeira ? undefined : SectionType.NEXT_PAGE,
  };
}

module.exports = { Contexto, estilos, cabecalhoRodape, propriedadesSecao, RETRATO, PAISAGEM, AZUL, AZUL_CLARO, AZUL_MUITO_CLARO, TINTA, SUAVE,
  LINHA, VERDE_CLARO, CINZA_CLARO, AMBAR, FONTE, MONO, tamanhoPng, PX_POR_DXA };
