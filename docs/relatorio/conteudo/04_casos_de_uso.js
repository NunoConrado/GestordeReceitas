// Capítulo 4: casos de uso (diagramas, matriz por perfil e descrição de cada caso de uso).
const { UC, MATRIZ, PERFIS } = require("./_casos_uso_dados");

module.exports = (c, d, L) => {
  const perfis = ["Operador", "Técnico de Processo", "Aprovador (Qualidade)", "Administrador"];

  const matriz = UC.map((u) => [
    { t: u.id, alinhar: "centro" },
    u.nome,
    ...MATRIZ[u.id].map((x) => ({ t: x === "X" ? "X" : x === "C" ? "consulta" : "", alinhar: "centro", fundo: x === "X" ? L.AZUL_CLARO : x === "C" ? L.VERDE_CLARO : undefined })),
  ]);

  const descricao = (u) => {
    const linhas = [
      ["Atores", u.atores.join(", ")],
      ["Objetivo", u.objetivo],
    ];
    if (u.ext) linhas.push(["Relação", u.ext.replace(/^estende/, "Estende").replace(/^inclui/, "Inclui")]);
    linhas.push(["Pré-condições", u.pre.length === 1 ? u.pre[0] : { pontos: u.pre }]);
    linhas.push(["Fluxo principal", { numerada: u.fluxo }]);
    linhas.push(["Alternativas e exceções", { pontos: u.alt }]);
    linhas.push(["Pós-condição", u.pos]);
    linhas.push(["Requisitos e regras", `${u.rf}${u.rn && u.rn !== "—" ? ` · ${u.rn}` : ""}`]);
    linhas.push(["Ecrãs", u.ecras]);
    return c.tabela({
      cab: [], semCab: true, zebra: false, juntar: true, larg: [1750, 7650], fonte: 19,
      linhas: linhas.map((l) => [{ t: l[0], negrito: true, fundo: L.AZUL_MUITO_CLARO }, l[1]]),
    });
  };

  return [
    c.h1("Casos de uso", { id: "uc" }),
    c.p(`O sistema tem ${UC.length} casos de uso, que cobrem todos os requisitos funcionais. Cada um tem um identificador (UC01 a UC${UC.length}), que aparece na tabela de requisitos e na matriz de rastreabilidade (capítulo {sec:rastreabilidade}). Os atores são os quatro perfis de utilizador do capítulo {sec:enq}.`),

    c.h2("Matriz dos casos de uso por perfil", { id: "uc-matriz" }),
    c.p("A tabela mostra que perfil pode usar cada caso de uso. «X» quer dizer que o perfil o usa por inteiro e «consulta» que só pode ver os dados, sem alterar nada. A aplicação impõe isto no servidor, em cada pedido (RS04), e há um teste que percorre todas as páginas para cada perfil.", { manter: true }),
    ...c.tabela({
      id: "tab-uc-perfis", legenda: "Casos de uso por perfil.",
      cab: ["UC", "Caso de uso", ...perfis.map((p) => p.replace(" (Qualidade)", ""))], larg: [560, 3350, 1050, 1150, 1150, 1150], fonte: 18,
      linhas: matriz,
    }),

    c.h2("Diagramas de casos de uso", { id: "uc-diagramas" }),
    c.p("Para os diagramas ficarem legíveis, os casos de uso estão repartidos por duas figuras. A {fig:uc1} mostra o circuito das receitas, desde os dados mestre até à aprovação e à atribuição (UC03 a UC10 e UC13). A {fig:uc2} mostra os acessos, a produção e a consulta (UC01, UC02, UC11, UC12, UC14 e UC15)."),
    c.p("Há quatro relações entre casos de uso. Na relação «extend», o caso de uso que estende acrescenta um passo opcional ao outro: o UC07 (submeter) estende o UC06 (editar a versão), o UC13 (comparar) estende o UC08 (decidir) e o UC15 (exportar) estende o UC14 (consultar). Na relação «include», o caso de uso incluído faz sempre parte do outro: o UC12 (executar um lote) inclui o UC11, porque o Operador consulta a receita vigente antes de iniciar o lote. O UC01 serve todos os perfis."),
    ...c.figura("docs/diagramas/saida/casos-de-uso-1.png", { id: "uc1", legenda: "Casos de uso: receitas, versões e aprovação.", alturaPx: 560,
      alt: "Diagrama de casos de uso com o Técnico de Processo, o Administrador e o Aprovador e os casos de uso UC03 a UC10 e UC13" }),
    ...c.figura("docs/diagramas/saida/casos-de-uso-2.png", { id: "uc2", legenda: "Casos de uso: acessos, produção e consulta.", alturaPx: 400,
      alt: "Diagrama de casos de uso com o Operador, o Administrador, o Aprovador e o Técnico e os casos de uso UC01, UC02, UC11, UC12, UC14 e UC15" }),

    c.h2("Descrição dos casos de uso", { id: "uc-desc" }),
    c.p("Cada descrição segue o comportamento da aplicação tal como está implementada. As alternativas e exceções incluem as recusas do sistema, que têm testes (capítulo {sec:test}). Os ecrãs citados estão no capítulo {sec:prot}.", { manter: true }),
    ...UC.flatMap((u) => [c.h3(`${u.id}  ${u.nome}`), ...descricao(u)]),
  ];
};
