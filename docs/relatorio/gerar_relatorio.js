// Gera o relatório do trabalho E2 (GesRec) em Word e em PDF.
//
// Uso (na raiz do projeto):
//   NODE_PATH=$(npm root -g) node docs/relatorio/gerar_relatorio.js
//
// Precisa de: Node com o pacote docx, LibreOffice (soffice) para o PDF e o Python com o pypdf, que serve para
// ler os números de página dos títulos e preencher o índice. Os dados (tabelas da base de dados, testes, Git,
// wireframes) vêm de docs/relatorio/dados/*.json, escritos por extrair_dados.py.
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const D = require("docx");
const L = require("./lib");

const RAIZ = path.resolve(__dirname, "..", "..");
const SAIDA = path.join(__dirname, "saida");
const NOME = "GesRec_relatorio_E2";
const TEXTO_CAB = "GesRec · Gestão de receitas de máquina";
const TEXTO_ROD = "Trabalho E2 · Projeto n.º 7 · Nuno Manuel Conrado Silva";

function ler(nome) { return JSON.parse(fs.readFileSync(path.join(__dirname, "dados", `${nome}.json`), "utf8")); }
const dados = {
  bd: ler("bd"), classes: ler("classes"), sql: ler("sql"), testes: ler("testes"), wireframes: ler("wireframes"),
  metricas: ler("metricas"), git: ler("git"),
  desempenho: JSON.parse(fs.readFileSync(path.join(RAIZ, "docs", "desempenho", "resultados.json"), "utf8")),
};

const MODULOS = [
  "00_resumo", "01_enquadramento", "02_processo", "03_requisitos", "04_casos_de_uso", "05_classes",
  "06_base_de_dados", "07_prototipo", "08_testes", "09_git", "10_rastreabilidade", "11_anexos",
].map((n) => path.join(__dirname, "conteudo", `${n}.js`)).filter((f) => fs.existsSync(f));

// ---------------------------------------------------------------------------- capa
function capa() {
  const logo = fs.readFileSync(path.join(__dirname, "recursos", "logo.png"));
  const t = (text, size, extra = {}) => new D.TextRun({ text, size, font: L.FONTE, ...extra });
  return [
    new D.Paragraph({ spacing: { before: 1400, after: 0 }, children: [new D.ImageRun({ type: "png", data: logo, transformation: { width: 84, height: 84 } })] }),
    new D.Paragraph({ spacing: { before: 700, after: 0 }, children: [t("GesRec", 112, { bold: true, color: L.AZUL })] }),
    new D.Paragraph({ spacing: { before: 0, after: 300 }, children: [t("Gestão de receitas de máquina", 50, { color: L.TINTA })] }),
    new D.Paragraph({ spacing: { before: 0, after: 360 }, border: { bottom: { style: D.BorderStyle.SINGLE, size: 12, color: L.AZUL, space: 8 } }, children: [] }),
    new D.Paragraph({ spacing: { before: 0, after: 80 }, children: [t("Trabalho E2 · Projeto n.º 7", 30, { bold: true })] }),
    new D.Paragraph({ spacing: { before: 0, after: 240 }, children: [t("Área A. Produção e manutenção industrial", 30)] }),
    new D.Paragraph({ spacing: { before: 0, after: 0 }, children: [t("Processo, requisitos, casos de uso, diagrama de classes, base de dados, protótipo, testes e controlo de versões.", 24, { color: L.SUAVE })] }),
    new D.Paragraph({ spacing: { before: 4300, after: 80 }, children: [t("Nuno Manuel Conrado Silva", 30, { bold: true })] }),
    new D.Paragraph({ spacing: { before: 0, after: 0 }, children: [t("dezembro de 2026", 26, { color: L.SUAVE })] }),
  ];
}

// ---------------------------------------------------------------------------- montagem
const chave = (h) => `${h.num} ${h.titulo}`.replace(/\s+/g, " ");

function juntar(blocos) {
  // junta os blocos seguidos de igual orientação e separa os de paisagem
  const secoes = [];
  let atual = null;
  for (const b of blocos) {
    if (b && b.__paisagem) {
      secoes.push({ paisagem: true, filhos: b.filhos });
      atual = null;
    } else {
      if (!atual) { atual = { paisagem: false, filhos: [] }; secoes.push(atual); }
      atual.filhos.push(b);
    }
  }
  return secoes;
}

function construir(refsAnteriores, paginas) {
  const c = new L.Contexto(refsAnteriores, { raiz: __dirname });
  const corpo = [];
  for (const f of MODULOS) corpo.push(...require(f)(c, dados, L).flat(Infinity));

  const entradasIndice = c.cabecalhos.filter((h) => h.nivel <= 2).map((h, i) => ({
    title: `${h.num}  ${h.titulo}`, level: h.nivel, page: paginas ? String(paginas[chave(h)] ?? "") : "0", href: h.marca,
  }));
  const indice = [
    new D.Paragraph({ style: "TituloIndice", children: [new D.TextRun({ text: "Índice" })] }),
    new D.TableOfContents("Índice", { hyperlink: true, headingStyleRange: "1-2", cachedEntries: entradasIndice, beginDirty: false }),
  ];

  const secoes = [];
  secoes.push({ properties: L.propriedadesSecao(L.RETRATO, false, true), children: capa() });
  const hf = L.cabecalhoRodape(L.RETRATO, TEXTO_CAB, TEXTO_ROD);
  secoes.push({ properties: L.propriedadesSecao(L.RETRATO, false), headers: { default: hf.cab }, footers: { default: hf.rod }, children: indice });
  for (const s of juntar(corpo)) {
    const orient = s.paisagem ? L.PAISAGEM : L.RETRATO;
    const h = L.cabecalhoRodape(orient, TEXTO_CAB, TEXTO_ROD);
    secoes.push({ properties: L.propriedadesSecao(orient, s.paisagem), headers: { default: h.cab }, footers: { default: h.rod }, children: s.filhos });
  }
  const doc = new D.Document({
    creator: "Nuno Manuel Conrado Silva", title: "GesRec: gestão de receitas de máquina", description: "Relatório do trabalho E2, projeto n.º 7",
    language: "pt-PT",
    styles: L.estilos(), numbering: { config: c.configNumeracao() }, sections: secoes,
  });
  return { doc, c };
}

async function escrever(doc, ficheiro) {
  const buf = await D.Packer.toBuffer(doc);
  fs.writeFileSync(ficheiro, buf);
  // o Word recusa ficheiros com entradas de pasta no ZIP quando o abre através de serviços de co-edição
  try { execFileSync("zip", ["-d", ficheiro, "*/"], { stdio: "ignore" }); } catch (e) { /* não havia pastas */ }
}

function converterPdf(docx) {
  const candidatos = fs.existsSync("/root/.claude/skills/synced") ? fs.readdirSync("/root/.claude/skills/synced").map((d) => path.join("/root/.claude/skills/synced", d, "docx", "scripts", "office", "soffice.py")).filter(fs.existsSync) : [];
  if (candidatos.length) execFileSync("python3", [candidatos[0], "--headless", "--convert-to", "pdf", "--outdir", path.dirname(docx), docx], { stdio: "ignore", timeout: 240000 });
  else execFileSync("soffice", ["--headless", "--convert-to", "pdf", "--outdir", path.dirname(docx), docx], { stdio: "ignore", timeout: 240000 });
}

function paginasDosTitulos(pdf) {
  const saida = execFileSync("python3", [path.join(__dirname, "paginas_do_pdf.py"), pdf], { encoding: "utf8" });
  const mapa = {};
  for (const e of JSON.parse(saida)) if (!(e.titulo in mapa)) mapa[e.titulo] = e.pagina;
  return mapa;
}

async function principal() {
  fs.mkdirSync(SAIDA, { recursive: true });
  const docx = path.join(SAIDA, `${NOME}.docx`), pdf = path.join(SAIDA, `${NOME}.pdf`);
  const soDocx = process.argv.includes("--so-docx");

  // 1.ª passagem: recolhe os números das figuras, das tabelas e das secções
  let r = construir({}, null);
  let refs = r.c.refs;
  // 2.ª: já com as referências, mas com o índice a zeros, para medir as páginas
  r = construir(refs, null);
  refs = r.c.refs;
  if (r.c.por_resolver.size) {
    const msg = "Referências por resolver: " + [...r.c.por_resolver].join(", ");
    if (process.argv.includes("--tolerar-refs")) console.warn("Aviso (só em desenvolvimento): " + msg);
    else throw new Error(msg);
  }
  await escrever(r.doc, docx);
  if (soDocx) { console.log("Word escrito (sem PDF):", docx); return; }

  let paginas = null;
  for (let volta = 0; volta < 4; volta++) {
    converterPdf(docx);
    const medidas = paginasDosTitulos(pdf);
    if (paginas && JSON.stringify(medidas) === JSON.stringify(paginas)) break;
    paginas = medidas;
    r = construir(refs, paginas);
    await escrever(r.doc, docx);
  }
  converterPdf(docx);
  const finais = paginasDosTitulos(pdf);
  const diferem = Object.keys(paginas).filter((t) => paginas[t] !== finais[t]);
  if (diferem.length) console.warn("Atenção: índice desatualizado em", diferem.slice(0, 5));
  const nPag = execFileSync("pdfinfo", [pdf], { encoding: "utf8" }).match(/Pages:\s+(\d+)/)[1];
  console.log(`Relatório gerado: ${docx}\n                  ${pdf} (${nPag} páginas)`);
  fs.writeFileSync(path.join(SAIDA, "refs.json"), JSON.stringify(refs, null, 1));
}

principal().catch((e) => { console.error(e); process.exit(1); });
