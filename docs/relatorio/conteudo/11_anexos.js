// Capítulo 11: anexos (instalar e executar, lista dos testes e referências).
const R = require("./_requisitos_dados");

const quebravel = (nome) => nome.replace(/_/g, "_​");

module.exports = (c, d, L) => {
  // para cada teste, os requisitos que o citam
  const cobre = new Map();
  const acrescentar = (lista) => { for (const r of lista) for (const t of r.testes) { if (!cobre.has(t)) cobre.set(t, []); cobre.get(t).push(r.id); } };
  [R.RF, R.RN, R.RS, R.RI, R.RNF].forEach(acrescentar);

  const contas = [
    ["admin", "Administrador"], ["rmoreira", "Técnico de Processo"], ["salmeida", "Técnico de Processo"],
    ["cpinto", "Aprovador (Qualidade)"], ["tcosta", "Operador"], ["irocha", "Operador"],
  ];

  const tabelaDeTestes = (ficheiro) => {
    const f = d.testes.ficheiros[ficheiro];
    return c.tabela({
      cab: ["Teste", "Casos", "Verifica"], larg: [5900, 700, 2800], fonte: 16, alinhar: [null, "centro"],
      linhas: f.funcoes.map((x) => [`\`${quebravel(x.nome)}\``, String(x.casos), (cobre.get(x.nome) || []).join(", ") || "—"]),
    });
  };

  const descricao = {
    "test_bd_regras.py": "Base de dados: estrutura, dados de exemplo, regras de negócio, privilégios e consultas.",
    "test_util.py": "Funções de apoio: números, datas, texto e paginação.",
    "test_fluxos_app.py": "Fluxos da aplicação, vistos pela interface.",
    "test_seguranca_app.py": "Segurança e permissões.",
    "test_e2e_navegador.py": "Navegador real (Chrome).",
  };
  const ordemFicheiros = ["test_bd_regras.py", "test_fluxos_app.py", "test_seguranca_app.py", "test_util.py", "test_e2e_navegador.py"];
  for (const f of Object.keys(d.testes.ficheiros)) if (!ordemFicheiros.includes(f)) throw new Error("Ficheiro de testes sem lugar no anexo: " + f);

  return [
    c.h1("Anexos", { id: "anexos" }),

    // ------------------------------------------------------------------ instalar e executar
    c.h2("Instalar e executar", { id: "anexo-instalar" }),
    c.p("**Precisa de:** Python 3 (a aplicação foi testada com a versão 3.13), MySQL 8.0.16 ou superior (testada com a 8.0.46) e, para ver os dados, um navegador. O MySQL Workbench é opcional. O Chrome só é preciso para os testes no navegador. O Node.js, o LibreOffice e o Graphviz só servem para voltar a gerar o relatório e os diagramas.", { manter: true }),
    ...c.numerada([
      "Obter o código: `git clone https://github.com/NunoConrado/gestordereceitas` e entrar na pasta `gestordereceitas`.",
      "Criar o ambiente virtual e instalar as dependências. No Windows: `python -m venv .venv`, `.venv\\Scripts\\activate` e `pip install -r requirements.txt`. No Linux e no macOS: `python3 -m venv .venv`, `source .venv/bin/activate` e `pip install -r requirements.txt`.",
      "Criar a base de dados, de uma de duas maneiras: abrir `db/gesrec_schema.sql` no MySQL Workbench e executá-lo (secção {sec:bd-workbench}), ou definir `GESREC_ADMIN_USER` e `GESREC_ADMIN_PASSWORD` com uma conta do MySQL que possa criar bases de dados e correr `python db/carregar_bd.py`. Em qualquer dos casos, a base de dados `gesrec` é apagada e criada de novo, com os dados de exemplo e a conta `gesrec_app`.",
      "Opcional: copiar `.env.example` para `.env` e ajustar a configuração (ligação à base de dados, chave secreta, expiração da sessão). Sem `.env`, a aplicação usa valores de desenvolvimento e o ecrã de entrada não mostra as contas de demonstração; o `.env.example` traz `GESREC_DEMO=1`, que as mostra.",
      "Arrancar a aplicação com `python run.py` e abrir `http://127.0.0.1:5000` no navegador.",
    ]),
    c.p("Para entrar, a base de dados de exemplo tem estas contas, todas com a mesma palavra-passe de demonstração, `GesRec2026!`:", { manter: true, depois: 60 }),
    ...c.tabela({
      id: "tab-contas", legenda: "Contas de demonstração.",
      cab: ["Utilizador", "Perfil"], larg: [3000, 4000], fonte: 18, largura: 7000, linhas: contas.map(([u, p]) => [`\`${u}\``, p]),
    }),
    ...c.nota(["As contas e a palavra-passe de demonstração, tal como a palavra-passe da conta `gesrec_app` no script, existem só para experimentar o protótipo. Numa instalação real trocam-se todas, define-se uma chave secreta própria em `GESREC_SECRET_KEY`, liga-se a aplicação por HTTPS (`GESREC_HTTPS=1`) e deixa-se `GESREC_DEMO` a 0, para o ecrã de entrada não mostrar contas nem palavras-passe (RS16)."], { titulo: "Atenção.", cor: L.AMBAR, fundo: "FFF7E6" }),
    c.p("**Correr os testes.** Instalar também `requirements-dev.txt`, definir as variáveis `GESREC_ADMIN_USER` e `GESREC_ADMIN_PASSWORD` (a conta que cria as bases de dados de teste) e correr `python -m pytest tests -q`. Os testes no navegador usam o Chrome em `/usr/bin/google-chrome`; noutro sítio, define-se `CHROME_PATH`. Sem o Playwright ou sem o Chrome, esses testes são ignorados.", {}),
    c.p("**Voltar a gerar o que é gerado.** Cada passo está explicado na pasta respetiva.", { manter: true, depois: 60 }),
    ...c.tabela({
      id: "tab-regerar", legenda: "Como voltar a gerar os documentos e as imagens.",
      cab: ["O quê", "Comando"], larg: [3300, 6100], fonte: 18,
      linhas: [
        ["Capturas de ecrã (com a aplicação a correr)", "`python scripts/capturar_ecras.py`"],
        ["Wireframes", "`python docs/mockups/gerar_mockups.py`"],
        ["Diagramas", "`python docs/diagramas/gerar_diagramas.py`"],
        ["Medição de desempenho", "`python scripts/medir_desempenho.py --json docs/desempenho/resultados.json`"],
        ["Dados do relatório", "`python docs/relatorio/extrair_dados.py` (e, com `--testes`, corre os testes e guarda o resultado)"],
        ["Este relatório, em Word e em PDF", "`node docs/relatorio/gerar_relatorio.js`"],
      ],
    }),

    // ------------------------------------------------------------------ lista de testes
    c.h2("Lista dos testes automáticos", { id: "anexo-testes" }),
    c.p(`Os ${d.testes.total} casos de teste vêm de ${Object.values(d.testes.ficheiros).reduce((a, f) => a + f.funcoes.length, 0)} funções de teste. A coluna «Casos» conta os casos de cada função (as funções parametrizadas correm várias vezes) e a coluna «Verifica» diz que requisitos do capítulo {sec:req} citam o teste. Uma lista com «—» é de um teste que verifica um pormenor sem ser a prova de um requisito em particular. A lista é lida dos ficheiros de teste.`, {}),
    ...ordemFicheiros.flatMap((f) => [
      c.p(`**\`${f}\`**: ${descricao[f]} ${d.testes.ficheiros[f].total} casos.`, { manter: true, antes: 100, depois: 40 }),
      ...tabelaDeTestes(f),
    ]),

    // ------------------------------------------------------------------ referências
    c.h2("Referências", { id: "anexo-ref" }),
    c.p("Documentação de referência dos programas e das normas em que o trabalho se apoia.", { manter: true, depois: 60 }),
    ...c.tabela({
      id: "tab-referencias", legenda: "Referências.",
      cab: ["Referência", "Endereço"], larg: [5000, 4400], fonte: 17, juntar: true,
      linhas: [
        ["MySQL 8.0 Reference Manual (restrições CHECK, gatilhos, SIGNAL, privilégios)", "dev.mysql.com/doc/refman/8.0/en"],
        ["Flask, documentação", "flask.palletsprojects.com"],
        ["PyMySQL, documentação", "pymysql.readthedocs.io"],
        ["bcrypt, biblioteca para Python", "pypi.org/project/bcrypt"],
        ["ReportLab, guia do utilizador (geração de PDF)", "docs.reportlab.com"],
        ["Playwright para Python (testes no navegador)", "playwright.dev/python"],
        ["pytest, documentação", "docs.pytest.org"],
        ["Graphviz, documentação (diagramas)", "graphviz.org/documentation"],
        ["Git, documentação", "git-scm.com/doc"],
        ["OWASP Cheat Sheet Series (armazenamento de palavras-passe, CSRF, injeção)", "cheatsheetseries.owasp.org"],
        ["W3C, Web Content Accessibility Guidelines 2.1 (contraste mínimo, nível AA)", "w3.org/TR/WCAG21"],
        ["Regulamento (UE) 2016/679, Regulamento Geral sobre a Proteção de Dados", "eur-lex.europa.eu"],
        ["Tipos de letra B612 e Barlow Semi Condensed (licença SIL OFL 1.1)", "`gesrec/static/fonts/`"],
      ],
    }),
  ];
};
