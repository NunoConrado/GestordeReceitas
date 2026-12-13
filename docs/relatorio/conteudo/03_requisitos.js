// Capítulo 3: requisitos funcionais, não funcionais, de segurança, de sistema e de interface, e regras de negócio.
const R = require("./_requisitos_dados");

module.exports = (c, d, L) => {
  const prioNome = { E: "E", I: "I", D: "D" };
  const contar = (p) => R.RF.filter((r) => r.prio === p).length;
  const plural = (n, s, p) => `${n} ${n === 1 ? s : p}`;
  const fundoEstado = { medido: L.VERDE_CLARO, testado: L.VERDE_CLARO, parcial: "FFF1D6", "por verificar": "F8E3DF" };
  const nomeEstado = { medido: "Medido", testado: "Testado", parcial: "Parcial", "por verificar": "Por verificar" };

  return [
    c.h1("Requisitos", { id: "req" }),
    c.p("Os requisitos saem dos problemas e das necessidades do capítulo {sec:enq}. Cada um tem um identificador, para se poder segui-lo até aos casos de uso (capítulo {sec:uc}), às classes e às tabelas (capítulos {sec:cls} e {sec:bd}) e aos testes (capítulo {sec:test}). A matriz completa está no capítulo {sec:rastreabilidade}."),
    c.p("**Convenções.** RF é um requisito funcional, RNF um não funcional, RS de segurança, RSis de sistema e RI de interface. As regras de negócio são RN01 a RN16 e os casos de uso UC01 a UC15. Na prioridade, E é essencial, I importante e D desejável. Os nomes de tabelas, colunas, ficheiros e testes escrevem-se em letra de máquina."),

    // ------------------------------------------------------------------------ funcionais
    c.h2("Requisitos funcionais", { id: "rf" }),
    c.p(`São ${R.RF.length} requisitos funcionais: ${contar("E")} essenciais, ${contar("I")} importantes e ${contar("D")} desejáveis. Descrevem o que o sistema faz, agrupados por tema.`, { manter: true }),
    ...c.tabela({
      id: "tab-rf", legenda: "Requisitos funcionais.",
      cab: ["ID", "Tema", "Requisito", "Prio.", "Casos de uso"], larg: [620, 1150, 5200, 650, 1050], alinhar: ["centro", null, null, "centro", "centro"], fonte: 18,
      linhas: R.RF.map((r) => [r.id, r.modulo, r.texto, prioNome[r.prio], r.uc]),
    }),

    // ------------------------------------------------------------------------ não funcionais
    c.h2("Requisitos não funcionais", { id: "rnf" }),
    c.p("Os requisitos não funcionais dizem como o sistema se deve comportar. A coluna «Estado» diz, com honestidade, o que ficou verificado: **medido** quando há uma medição, **testado** quando há um teste automático, **parcial** quando só se verificou uma parte e **por verificar** quando depende de pessoas ou de uma instalação real e não se pôde medir aqui.", { manter: true }),
    ...c.tabela({
      id: "tab-rnf", legenda: "Requisitos não funcionais e o que ficou verificado.",
      cab: ["ID", "Categoria", "Requisito", "Como se verifica", "Estado"], larg: [880, 1500, 2800, 2900, 1000], alinhar: ["centro"], fonte: 18,
      linhas: R.RNF.map((r) => [r.id, r.categoria || r.cat, r.texto, r.verif, { t: nomeEstado[r.estado], fundo: fundoEstado[r.estado], alinhar: "centro", negrito: true }]),
    }),

    // ------------------------------------------------------------------------ segurança
    c.h2("Requisitos de segurança", { id: "rs" }),
    c.p("A segurança pensou-se por camadas: a base de dados impõe as regras e limita o que a aplicação pode fazer, e a aplicação verifica quem é cada utilizador e o que pode fazer em cada pedido. A última coluna conta os testes automáticos que verificam o requisito; os nomes estão no capítulo {sec:rastreabilidade}.", { manter: true }),
    ...c.tabela({
      id: "tab-rs", legenda: "Requisitos de segurança.",
      cab: ["ID", "Requisito", "Como se cumpre", "Testes"], larg: [620, 3900, 3500, 900], alinhar: ["centro", null, null, "centro"], fonte: 18,
      linhas: R.RS.map((r) => [r.id, r.texto, r.mec + (r.nota ? ` ${r.nota}` : ""), r.testes.length ? plural(r.testes.length, "teste", "testes") : "Não testável aqui"]),
    }),

    // ------------------------------------------------------------------------ sistema
    c.h2("Requisitos de sistema", { id: "rsis" }),
    c.p("Os requisitos de sistema fixam o ambiente em que a aplicação corre.", { manter: true }),
    ...c.tabela({
      id: "tab-rsis", legenda: "Requisitos de sistema.",
      cab: ["ID", "Categoria", "Requisito", "Como se cumpre"], larg: [720, 1350, 4100, 3250], alinhar: ["centro"], fonte: 18,
      linhas: R.RSIS.map((r) => [r.id, r.cat, r.texto, r.como]),
    }),

    // ------------------------------------------------------------------------ interface
    c.h2("Requisitos de interface", { id: "ri" }),
    c.p("Os requisitos de interface dizem como a aplicação se apresenta e comunica. Os ecrãs que os concretizam estão no capítulo {sec:prot}.", { manter: true }),
    ...c.tabela({
      id: "tab-ri", legenda: "Requisitos de interface.",
      cab: ["ID", "Tipo", "Prio.", "Requisito"], larg: [620, 1250, 650, 6900], alinhar: ["centro", null, "centro"], fonte: 18,
      linhas: R.RI.map((r) => [r.id, r.tipo, r.prio, r.texto]),
    }),

    // ------------------------------------------------------------------------ regras de negócio
    c.h2("Regras de negócio", { id: "rn" }),
    c.p("As regras de negócio são as condições que o sistema tem de impor sempre, seja qual for o ecrã. Quase todas estão impostas na própria base de dados, por restrições e por gatilhos, de modo a valerem mesmo para quem escreva diretamente na base de dados. Cada uma tem testes que tentam violá-la (secção {sec:testes-bd}).", { manter: true }),
    ...c.tabela({
      id: "tab-rn", legenda: "Regras de negócio e onde são impostas.",
      cab: ["ID", "Regra", "Onde é imposta"], larg: [620, 4900, 3900], alinhar: ["centro"], fonte: 18,
      linhas: R.RN.map((r) => [r.id, r.regra, r.onde]),
    }),
    c.p("Algumas regras só a aplicação impõe, porque dependem de ações do utilizador e não de dados:", { manter: true, depois: 60 }),
    ...c.pontos(R.REGRAS_APLICACAO),
  ];
};
