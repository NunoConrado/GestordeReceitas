// Resumo (antes do capítulo 1): o que é a GesRec, o que o trabalho inclui e onde está cada parte.
const D = require("docx");
const R = require("./_requisitos_dados");
const { UC } = require("./_casos_uso_dados");

module.exports = (c, d, L) => {
  const n = (x) => String(x).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00A0");
  const tabelas = Object.keys(d.bd.tabelas);
  const nCheck = Object.values(d.bd.tabelas).reduce((a, t) => a + t.checks.length, 0);
  const classes = d.classes.filter((k) => k.estereotipo !== "enumeração");
  const enums = d.classes.filter((k) => k.estereotipo === "enumeração");
  const assoc = d.classes.filter((k) => k.associacao);
  const prio = (p) => R.RF.filter((r) => r.prio === p).length;
  const t = d.testes;
  const porFicheiro = (f) => t.ficheiros[f].total;
  const commits = d.git.commits.length;
  const nPais = (x) => (Array.isArray(x.pais) ? x.pais.length : String(x.pais || "").split(/\s+/).filter(Boolean).length);
  const fusoes = d.git.commits.filter((x) => nPais(x) > 1).length;
  const linhasCodigo = d.metricas.python_aplicacao + d.metricas.modelos_html + d.metricas.css + d.metricas.javascript;

  const linhas = [
    ["Requisitos", `${R.RF.length} funcionais (${prio("E")} essenciais, ${prio("I")} importantes, ${prio("D")} desejáveis), ${R.RNF.length} não funcionais, ${R.RS.length} de segurança, ${R.RSIS.length} de sistema, ${R.RI.length} de interface e ${R.RN.length} regras de negócio`],
    ["Casos de uso", `${UC.length} casos de uso para 4 perfis de utilizador, com 2 diagramas de casos de uso e 2 diagramas de processo`],
    ["Diagrama de classes", `${classes.length} classes (${assoc.length} delas de associação) e ${enums.length} enumerações; 2 diagramas de estados`],
    ["Base de dados", `${tabelas.length} tabelas com 2 ligações N:N, ${d.bd.gatilhos.length} gatilhos, ${nCheck} restrições CHECK, ${d.bd.vistas.length} vistas, ${d.sql.consultas.length} consultas de demonstração e ${d.sql.testes.length} testes SQL, num script de ${d.sql.linhas_script} linhas para o MySQL Workbench`],
    ["Protótipo", `${d.wireframes.length} wireframes e uma aplicação web funcional (${n(linhasCodigo)} linhas de Python, HTML, CSS e JavaScript) com 25 capturas de ecrã`],
    ["Testes", `${t.total} testes automáticos, todos a passar: ${porFicheiro("test_bd_regras.py")} à base de dados, ${porFicheiro("test_fluxos_app.py")} aos fluxos da aplicação, ${porFicheiro("test_seguranca_app.py")} à segurança, ${porFicheiro("test_util.py")} a funções de apoio e ${porFicheiro("test_e2e_navegador.py")} num navegador real`],
    ["Desempenho", `Medido com ${n(d.desempenho.contagens.versao_receita)} versões, ${n(d.desempenho.contagens.execucao)} lotes e ${n(d.desempenho.contagens.auditoria)} registos de auditoria: a página mais lenta demora ${Math.round(d.desempenho.pior_pagina_ms)} ms (limite de 2 000 ms)`],
    ["Git", `${commits} commits em ${d.git.ramos.length} ramos, com ${fusoes} fusões e etiquetas de versão (contados até à geração deste documento, secção {sec:git-hist})`],
  ];

  const grelha = [
    ["Requisitos", "15%", "{sec:req}", "Requisitos funcionais, não funcionais, de segurança, de sistema e de interface; regras de negócio"],
    ["Processo", "5%", "{sec:proc}", "Processo de negócio (com e sem a GesRec) e processo de desenvolvimento"],
    ["Casos de uso", "15%", "{sec:uc}", "Atores, diagramas, matriz por perfil e descrição dos 15 casos de uso"],
    ["Diagrama de classes", "10%", "{sec:cls}", "Classes, associações, enumerações e diagramas de estados"],
    ["Base de dados", "25%", "{sec:bd}", "Modelo, dicionário de dados, gatilhos, vistas, consultas e testes SQL"],
    ["Protótipo e mockups", "10%", "{sec:prot}", "Wireframes de cada ecrã e capturas da aplicação em funcionamento"],
    ["Testes", "10%", "{sec:test}", "Estratégia, resultados, desempenho e limites"],
    ["Git", "10%", "{sec:git}", "Repositório, ramos, fusões, etiquetas e como executar o projeto"],
  ];

  return [
    new D.Paragraph({ style: "TituloIndice", pageBreakBefore: true, children: [new D.TextRun({ text: "Resumo" })] }),
    c.p("A GesRec é uma aplicação web para gerir as receitas das máquinas de uma fábrica. Guarda os parâmetros de cada receita, controla as versões e a sua aprovação, atribui às máquinas as versões aprovadas e regista, em cada lote produzido, a versão que foi usada. Assim, o Operador vê na máquina a receita certa e, mais tarde, é possível provar com que valores se fabricou um lote."),
    c.p("Este documento reúne o trabalho E2 do projeto n.º 7: a análise (processo, requisitos e casos de uso), a modelação (diagrama de classes e base de dados), o protótipo dos ecrãs, os testes e o controlo de versões com Git. A base de dados está num script para o MySQL Workbench e o protótipo é uma aplicação que corre sobre essa base de dados e foi testada de ponta a ponta."),
    ...c.tabela({ legenda: "O trabalho em números.", cab: ["Parte", "O que inclui"], larg: [1700, 7700], linhas, primeiraColunaNegrito: true }),
    c.p("O documento segue a grelha de avaliação do trabalho. O capítulo {sec:enq} dá o enquadramento e o capítulo {sec:rastreabilidade} liga cada requisito aos casos de uso, às tabelas e aos testes.", { manter: true, depois: 60 }),
    ...c.tabela({ legenda: "Onde está cada item da grelha de avaliação.", cab: ["Item", "Peso", "Cap.", "O que contém"], larg: [1900, 700, 700, 6100], alinhar: [null, "centro", "centro", null],
      linhas: grelha.map(([a, b, s, d2]) => [`**${a}**`, b, s, d2]) }),
  ];
};
