// Capítulo 5: diagrama de classes, associações, enumerações e diagramas de estados.
module.exports = (c, d, L) => {
  const porId = Object.fromEntries(d.classes.map((k) => [k.id, k]));
  const limpa = (s) => s.replace(/^[-+] /, "");
  const tabelaDe = { Utilizador: "utilizador", Receita: "receita", VersaoReceita: "versao_receita", Parametro: "parametro", ValorParametro: "versao_parametro",
    Maquina: "maquina", Atribuicao: "atribuicao", Execucao: "execucao", RegistoAuditoria: "auditoria" };
  const significado = {
    Utilizador: "Pessoa que usa a aplicação, com um perfil e uma palavra-passe guardada como resumo.",
    Receita: "O que se fabrica e como se identifica; agrupa as versões.",
    VersaoReceita: "Forma numerada de uma receita, com estado, criador, aprovador e o ciclo de decisão.",
    Parametro: "Grandeza de processo do catálogo, com unidade e limites absolutos opcionais.",
    ValorParametro: "Classe de associação: nominal, mínimo e máximo de um parâmetro numa versão.",
    Maquina: "Equipamento onde se produz, com estado.",
    Atribuicao: "Classe de associação: período em que uma versão vigora numa máquina.",
    Execucao: "Produção de um lote numa atribuição.",
    RegistoAuditoria: "Quem fez que ação, quando e sobre que entidade; só se insere.",
  };
  const classes = d.classes.filter((k) => k.estereotipo !== "enumeração");
  const enums = d.classes.filter((k) => k.estereotipo === "enumeração");
  const significadoEnum = {
    Perfil: { OPERADOR: "Operador", TECNICO: "Técnico de Processo", APROVADOR: "Aprovador (Qualidade)", ADMIN: "Administrador" },
    EstadoVersao: { RASCUNHO: "em edição", EM_REVISAO: "submetida, à espera de decisão", APROVADA: "pode ser atribuída a máquinas", REJEITADA: "recusada, com comentário", OBSOLETA: "retirada de uso, com motivo" },
    EstadoMaquina: { ATIVA: "recebe atribuições e lotes", EM_MANUTENCAO: "temporariamente fora de serviço", INATIVA: "desativada" },
    EstadoExecucao: { EM_CURSO: "lote a ser produzido", CONCLUIDA: "terminado, com quantidade", INTERROMPIDA: "terminado antes do fim, com motivo" },
  };
  const colunaDe = { Perfil: "utilizador.perfil", EstadoVersao: "versao_receita.estado", EstadoMaquina: "maquina.estado", EstadoExecucao: "execucao.estado" };

  return [
    c.h1("Diagrama de classes", { id: "cls" }),
    c.p(`O diagrama de classes representa o domínio da GesRec: as entidades, os seus atributos e operações e as relações entre elas. Cada classe corresponde a uma tabela da base de dados (capítulo {sec:bd}). A diferença é que a classe tem operações, ou seja, comportamento, e a tabela só guarda dados e restrições. As duas relações N:N são modeladas com classes de associação (a verde na {fig:classes}), porque a própria ligação tem dados: os valores de um parâmetro numa versão e o período em que uma versão vigora numa máquina. As enumerações guardam os estados e correspondem a colunas do tipo ENUM na base de dados.`),
    c.p(`O modelo tem ${classes.length} classes e ${enums.length} enumerações. A {fig:classes} está numa página própria, em formato horizontal, para os atributos se lerem bem.`),

    c.paisagem(() => [
      ...c.figura("docs/diagramas/saida/classes.png", {
        id: "classes", legenda: "Diagrama de classes da GesRec. As classes a verde são as classes de associação das duas relações N:N.", alturaPx: 590,
        alt: "Diagrama de classes com Utilizador, Receita, VersaoReceita, Parametro, ValorParametro, Maquina, Atribuicao, Execucao, RegistoAuditoria e quatro enumerações",
      }),
    ]),

    c.h2("Classes", { id: "cls-classes" }),
    c.p("A tabela resume a responsabilidade de cada classe, as suas operações e a tabela onde fica guardada. Os atributos completos, com os tipos, estão no diagrama e, para as tabelas, no dicionário de dados (secção {sec:dicionario}).", { manter: true }),
    ...c.tabela({
      id: "tab-classes", legenda: "Classes do modelo.",
      cab: ["Classe", "Responsabilidade", "Operações", "Tabela"], larg: [1500, 3200, 3000, 1700], fonte: 18, primeiraColunaNegrito: true,
      linhas: classes.map((k) => [k.nome, significado[k.id], k.operacoes.length ? k.operacoes.map(limpa).join(", ") : "Só se insere: sem operações de alteração", `\`${tabelaDe[k.id]}\``]),
    }),

    c.h2("Associações", { id: "cls-assoc" }),
    c.p("As multiplicidades lêem-se de uma classe para a outra. Por exemplo, «1 para 1..*» entre Receita e VersaoReceita quer dizer que uma receita tem uma ou mais versões e que cada versão pertence a uma só receita.", { manter: true }),
    ...c.tabela({
      id: "tab-assoc", legenda: "Associações entre as classes.",
      cab: ["Relação", "Multiplicidade", "Notas"], larg: [2600, 1500, 5300], fonte: 18,
      linhas: [
        ["Receita e VersaoReceita (composição)", "1 para 1..*", "Uma receita tem uma ou mais versões; a versão não existe sem a receita. A receita nasce com a versão 1."],
        ["Utilizador e VersaoReceita (criador)", "1 para *", "Quem cria a versão."],
        ["Utilizador e VersaoReceita (aprovador)", "0..1 para *", "Quem decide. Fica vazio até à decisão e tem de ser diferente do criador (RN04)."],
        ["VersaoReceita e Parametro", "* para *", "**N:N**, com a classe de associação ValorParametro. Um parâmetro só aparece uma vez por versão (RN08)."],
        ["Maquina e VersaoReceita", "* para *", "**N:N**, com a classe de associação Atribuicao. Só versões aprovadas e máquinas ativas (RN09); uma só atribuição em aberto por máquina e receita (RN10)."],
        ["Atribuicao e Execucao", "1 para *", "Um lote produz-se numa atribuição vigente (RN12). A atribuição liga o lote à máquina e à versão."],
        ["Utilizador e Atribuicao (atribuidor)", "1 para *", "Quem fez a atribuição."],
        ["Utilizador e Execucao (operador)", "1 para *", "Quem iniciou o lote."],
        ["Utilizador e RegistoAuditoria (autor)", "0..1 para *", "Quem fez a ação. Fica vazio quando não há utilizador, por exemplo numa tentativa de entrada com um nome desconhecido."],
      ],
    }),

    c.h2("Enumerações", { id: "cls-enum" }),
    ...c.tabela({
      id: "tab-enum", legenda: "Enumerações e o seu significado.",
      cab: ["Enumeração", "Coluna", "Valores"], larg: [1700, 2100, 5600], fonte: 18, primeiraColunaNegrito: true,
      linhas: enums.map((k) => [k.nome, `\`${colunaDe[k.id]}\``, k.atributos.map((v) => `\`${v}\`: ${significadoEnum[k.id][v]}`)]),
    }),

    c.h2("Diagramas de estados", { id: "cls-estados" }),
    c.p("Dois objetos têm um ciclo de vida com regras: a versão de receita e o lote. O diagrama da {fig:estados-versao} mostra os estados da versão e as condições de cada transição. Fora destas transições não há mais nenhuma (RN01): a base de dados recusa-as, mesmo que alguém escreva diretamente nela.", { manter: true }),
    ...c.figura("docs/diagramas/saida/estados-versao.png", { id: "estados-versao", legenda: "Estados de uma versão de receita.", alturaPx: 520,
      alt: "Diagrama de estados da versão: rascunho, em revisão, aprovada, rejeitada e obsoleta" }),
    c.p("As versões rejeitadas e as obsoletas são estados finais. Uma versão rejeitada não volta a ser editada: corrige-se numa nova versão, copiada dela. Uma versão obsoleta fica no histórico, com o motivo, e termina as atribuições em aberto."),
    c.p("A {fig:estados-lote} mostra o lote e a atribuição. Num lote, as duas saídas de «Em curso» são finais: depois de concluído ou interrompido, o lote já não se altera (RN13). Na atribuição, «vigente» quer dizer em aberto, sem data de fim; uma atribuição com data de início futura fica agendada e só vigora a partir dessa data.", { manter: true }),
    ...c.figura("docs/diagramas/saida/estados-lote-atribuicao.png", { id: "estados-lote", legenda: "Estados de um lote (execução) e de uma atribuição.", alturaPx: 380,
      alt: "Diagramas de estados do lote (em curso, concluída, interrompida) e da atribuição (vigente, terminada)" }),
  ];
};
