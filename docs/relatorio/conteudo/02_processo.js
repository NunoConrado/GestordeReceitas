// Capítulo 2: processo. Interpreta-se de duas maneiras: o processo de negócio (como a receita circula na
// fábrica) e o processo de desenvolvimento do próprio trabalho.
module.exports = (c, d, L) => {
  const t = d.testes;
  return [
    c.h1("Processo", { id: "proc" }),
    c.p("Neste capítulo descreve-se o processo de duas maneiras: primeiro o processo de negócio, ou seja, como uma receita circula na fábrica sem e com a GesRec; depois o processo de desenvolvimento, ou seja, como este trabalho foi feito, com que fases, ferramentas e critérios de qualidade."),

    c.h2("O processo de negócio sem a GesRec", { id: "proc-antes" }),
    c.p("Antes da aplicação, a receita de uma máquina é um ficheiro ou um papel que o Técnico de Processo mantém e que o Operador copia para o painel da máquina. A tabela compara, etapa a etapa, o que se passa hoje com o que a GesRec passa a garantir."),
    ...c.tabela({
      id: "antes-depois", legenda: "O processo sem e com a GesRec.",
      cab: ["Etapa", "Sem a GesRec", "Com a GesRec"], larg: [1700, 3500, 4200], primeiraColunaNegrito: true,
      linhas: [
        ["Criar ou alterar uma receita", "Edita-se uma folha de cálculo e fica uma cópia com outro nome.", "Cria-se uma nova versão numerada; só as versões em rascunho se editam (RN02, RN03)."],
        ["Validar os valores", "Depende de quem preenche.", "O editor exige mínimo ≤ nominal ≤ máximo, dentro dos limites absolutos do parâmetro (RN07)."],
        ["Aprovar", "Por conversa ou por e-mail, sem registo.", "O Aprovador decide na aplicação, não pode ser quem criou a versão (RN04) e a decisão fica registada (RN15)."],
        ["Levar a receita à máquina", "O Operador procura a receita e copia os valores.", "A máquina tem uma atribuição de uma versão aprovada (RN09) e o Operador vê-a no ecrã."],
        ["Produzir um lote", "Não fica ligado à receita usada.", "O lote só começa com uma atribuição vigente (RN12) e fica ligado à versão usada."],
        ["Provar o que se usou", "Reconstitui-se de memória e de papéis.", "A ficha de rastreabilidade do lote mostra a máquina, a versão, quem a aprovou e quando (RF27)."],
      ],
    }),

    c.h2("O processo de negócio com a GesRec", { id: "proc-com" }),
    c.p("Com a GesRec, o circuito divide-se em dois processos: a aprovação de uma versão, que tem a participação do Técnico de Processo e do Aprovador, e a produção, que vai da atribuição da versão a uma máquina até à rastreabilidade do lote. Os diagramas seguem a notação de pistas: cada coluna é um participante e os retângulos verdes são o que o sistema faz sozinho."),
    c.h3("Aprovação de uma versão"),
    ...c.figura("docs/diagramas/saida/processo-aprovacao.png", {
      id: "proc-aprovacao", legenda: "Processo de aprovação de uma versão de receita.",
      alt: "Diagrama de pistas com o Técnico de Processo, o sistema e o Aprovador, do rascunho à decisão",
    }),
    ...c.numerada([
      "O Técnico de Processo cria a receita (ou uma nova versão a partir de outra) e define os parâmetros, com o valor nominal, o mínimo e o máximo.",
      "Se algum valor for inválido, o ecrã mostra o erro junto ao campo e o técnico corrige. Nada se grava até todas as linhas estarem certas.",
      "O técnico submete a versão. O sistema passa-a a «Em revisão» e bloqueia os valores; a versão precisa de pelo menos um parâmetro (RN06).",
      "O Aprovador revê os valores e, se quiser, compara com a versão anterior (UC13).",
      "Se aprova, a versão fica «Aprovada»; o aprovador não pode ser quem a criou (RN04). Se rejeita, escreve o comentário, que é obrigatório (RN05), e a versão fica «Rejeitada». O técnico vê o comentário no painel e corrige numa nova versão, copiada da rejeitada.",
    ]),
    c.h3("Atribuição, produção e fim de vida"),
    ...c.figura("docs/diagramas/saida/processo-producao.png", {
      id: "proc-producao", legenda: "Processo de atribuição, produção e fim de vida de uma versão.",
      alt: "Diagrama de pistas com o Técnico de Processo, o sistema, o Operador e quem consulta a rastreabilidade",
    }),
    ...c.numerada([
      "O Técnico de Processo atribui a versão aprovada a uma máquina ativa. O sistema recusa versões que não estejam aprovadas, máquinas que não estejam ativas e uma segunda atribuição em aberto da mesma receita na mesma máquina (RN09, RN10).",
      "O Operador escolhe a máquina e lê a receita vigente, com os valores nominais e os limites.",
      "O Operador indica o código do lote e inicia-o. O sistema diz porque recusa, se for o caso: máquina com outro lote em curso, fora de serviço, sem atribuição vigente ou código repetido (RN12, RN14).",
      "O lote é produzido com os valores da receita. No fim, o Operador conclui-o, com a quantidade, ou interrompe-o, com o motivo. O lote fecha e já não se altera (RN13).",
      "O Aprovador, o Técnico ou o Administrador consultam a rastreabilidade do lote: máquina, versão, valores e aprovação.",
      "Mais tarde, a versão pode ser tornada obsoleta, com um motivo. As atribuições em aberto terminam (RN11) e as máquinas deixam de a usar.",
    ]),

    c.h2("O processo de desenvolvimento", { id: "proc-desenv" }),
    c.p("O trabalho fez-se por camadas, das que dependem de menos coisas para as que dependem de mais: primeiro os requisitos e as regras de negócio, no fim os testes, as medições e este documento. A ordem dos ramos no repositório (capítulo {sec:git}) reflete-o."),
    ...c.tabela({
      id: "fases", legenda: "Fases do desenvolvimento.",
      cab: ["Fase", "O que se fez", "Onde se vê"], larg: [1700, 5700, 2000], primeiraColunaNegrito: true,
      linhas: [
        ["Análise", "Problema, necessidades, requisitos, regras de negócio, casos de uso e processo.", "Capítulos {sec:enq} a {sec:uc}"],
        ["Modelação", "Diagrama de classes e modelo de dados, com as ligações N:N.", "Capítulos {sec:cls} e {sec:bd}"],
        ["Base de dados", "Script SQL com tabelas, gatilhos, vistas, dados de exemplo, consultas e testes. As regras de negócio ficam impostas na própria base de dados.", "Capítulo {sec:bd}"],
        ["Protótipo", "Wireframes de cada ecrã e uma aplicação web que os concretiza, sobre a mesma base de dados.", "Capítulo {sec:prot}"],
        ["Testes", "Testes automáticos à base de dados, aos fluxos, à segurança e no navegador, e medição de desempenho com dados em volume.", "Capítulo {sec:test}"],
        ["Integração", "Ramos por tema, fusões para o ramo principal e etiquetas de versão.", "Capítulo {sec:git}"],
      ],
    }),
    c.h3("Como se garante a qualidade"),
    ...c.pontos([
      "Cada regra de negócio (RN01 a RN16) é imposta pela base de dados e tem pelo menos um teste que tenta violá-la diretamente, sem passar pela aplicação.",
      `Cada requisito funcional essencial tem pelo menos um teste. A matriz do capítulo {sec:rastreabilidade} é conferida automaticamente com a lista de testes: se um teste citado não existir, o relatório não se gera.`,
      `A suite completa, com ${t.total} testes, corre antes de integrar o trabalho no ramo principal.`,
      "As medições de desempenho usam 10 000 versões e 100 000 lotes, porque com 7 versões tudo parece rápido.",
      "A aplicação liga-se à base de dados com uma conta de privilégios mínimos, verificada por testes, e os limites do que não se mediu ou não se testou ficam escritos (secção {sec:limites}).",
    ]),
    c.h3("Ferramentas"),
    ...c.tabela({
      id: "ferramentas", legenda: "Ferramentas usadas.",
      cab: ["Ferramenta", "Para quê"], larg: [3300, 6100], primeiraColunaNegrito: true,
      linhas: [
        ["MySQL 8.0 e MySQL Workbench", "Base de dados e execução do script SQL."],
        ["Python 3.13, Flask, PyMySQL e bcrypt", "Aplicação web e acesso à base de dados."],
        ["Jinja2, CSS e JavaScript simples", "Ecrãs, sem bibliotecas externas."],
        ["pytest e Playwright", "Testes automáticos e testes no navegador (Chrome)."],
        ["ReportLab e Graphviz", "PDF das fichas e dos relatórios de lote; diagramas de classes, entidade-relação e estados."],
        ["Git e GitHub", "Controlo de versões e alojamento do repositório."],
        ["Node.js (docx) e LibreOffice", "Geração deste documento em Word e em PDF."],
      ],
    }),
  ];
};
