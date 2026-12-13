// Capítulo 1: enquadramento (contexto, problema, necessidades, objetivos, âmbito, perfis, glossário).
module.exports = (c, d, L) => [
  c.h1("Enquadramento", { id: "enq" }),
  c.p("Numa fábrica, as receitas das máquinas costumam andar espalhadas por folhas de cálculo, papéis e pelo painel de cada máquina. Ninguém controla as versões, ninguém aprova as alterações e não fica registada a receita usada em cada lote. A GesRec nasce para resolver isto: é uma aplicação web que guarda os parâmetros de cada receita, controla as versões e as aprovações e regista a versão usada em cada lote."),

  c.h2("Contexto"),
  c.p("O modo como uma máquina fabrica um produto depende de vários parâmetros de processo, como temperaturas, pressões, velocidades e tempos. Ao conjunto destes parâmetros chama-se receita. Se a receita estiver errada ou desatualizada, aparecem peças defeituosas, desperdício de material e paragens."),
  c.p("O exemplo usado ao longo do trabalho é uma fábrica de peças de plástico com injetoras, uma extrusora e uma estufa de cura. Tem receitas como a «Tampa PP 45 mm» ou a «Caixa ABS 120x80», cada uma com parâmetros como a temperatura do cilindro, a pressão de injeção ou o tempo de arrefecimento."),

  c.h2("Problema e necessidades"),
  c.p("Na gestão manual das receitas, os problemas mais comuns são estes:", { manter: true, depois: 60 }),
  ...c.pontos([
    "Parâmetros copiados à mão ou desatualizados, o que leva a erros de configuração.",
    "Várias versões informais da mesma receita, sem se saber qual é a válida.",
    "Alterações feitas sem aprovação e sem registo de quem as fez, quando e porquê.",
    "Impossibilidade de provar, numa auditoria ou numa reclamação, que parâmetros foram usados num determinado lote.",
    "Tempo perdido no arranque da máquina a procurar e a introduzir os parâmetros.",
  ]),
  c.p("Destes problemas resultam seis necessidades, que a aplicação tem de cobrir. A última coluna indica os requisitos funcionais que as cumprem (capítulo {sec:req}).", { manter: true }),
  ...c.tabela({
    id: "necessidades", legenda: "Necessidades que a aplicação cobre.",
    cab: ["ID", "Necessidade", "Requisitos"], larg: [600, 6400, 2400], alinhar: ["centro"],
    linhas: [
      ["N1", "Ter as receitas e os respetivos parâmetros num só sítio, com valor nominal e limites.", "RF05 a RF11"],
      ["N2", "Controlar as versões e exigir aprovação antes de uma receita chegar à máquina.", "RF12 a RF17"],
      ["N3", "Fazer com que cada máquina só use versões aprovadas e vigentes.", "RF18 a RF21"],
      ["N4", "Registar cada execução com a versão usada.", "RF21 a RF23, RF27"],
      ["N5", "Guardar o histórico e a auditoria de todas as alterações.", "RF24 a RF26"],
      ["N6", "Controlar, por perfis, quem pode ver, criar, aprovar e usar receitas.", "RF01 a RF04"],
    ],
  }),

  c.h2("Finalidade e objetivos"),
  c.p("A GesRec serve para a produção definir, aprovar e usar receitas de máquina de forma controlada, com menos erros de configuração e com rastreabilidade. Para saber se o consegue, fixaram-se quatro objetivos, cada um com uma meta indicativa e a indicação de como se verifica."),
  ...c.tabela({
    id: "objetivos", legenda: "Objetivos e metas indicativas.",
    cab: ["ID", "Objetivo", "Meta indicativa", "Como se verifica"], larg: [550, 2300, 2900, 3650], alinhar: ["centro"],
    linhas: [
      ["O1", "Reduzir o tempo de preparação de uma máquina", "Consultar a receita válida em menos de 2 minutos", "RNF03: o Operador chega à receita em 1 ou 2 cliques (teste no navegador)"],
      ["O2", "Impedir o uso de receitas não aprovadas", "100% das execuções ligadas a uma versão aprovada", "RN12 imposta pela base de dados e testada"],
      ["O3", "Ter auditoria completa", "100% das alterações registadas (quem, quando e o quê)", "RF26 e RN15: registo na mesma transação e registos imutáveis"],
      ["O4", "Dar rastreabilidade por lote", "Versão usada num lote consultável em menos de 1 minuto", "RF27: ficha de rastreabilidade do lote, a um clique da lista"],
    ],
  }),
  c.p("As metas de tempo são indicativas: o que se mediu foi o número de cliques e o tempo de resposta da aplicação (secção {sec:desempenho}), não o tempo de uma pessoa a usá-la."),

  c.h2("Âmbito"),
  c.p("O âmbito foi limitado ao que se consegue construir, testar e demonstrar. Para simplificar o modelo de dados, esta versão não regista os valores efetivos medidos em cada lote nem os desvios, e o produto é um campo de texto da receita."),
  ...c.tabela({
    id: "ambito", legenda: "O que está dentro e fora do âmbito.",
    cab: ["Dentro do âmbito", "Fora do âmbito"], larg: [4700, 4700],
    linhas: [
      ["Gestão de máquinas e do catálogo de parâmetros", "Ligação em tempo real a PLC ou MES (o envio para a máquina é simulado)"],
      ["Receitas (com o produto indicado em texto), versões e fluxo de aprovação", "Valores efetivos medidos em cada lote e desvios"],
      ["Atribuição de versões a máquinas", "Planeamento da produção e ordens de fabrico completas"],
      ["Registo dos lotes com a versão usada", "Gestão de armazém e de matérias-primas"],
      ["Auditoria, utilizadores e perfis", "Manutenção de equipamentos e cálculo do OEE"],
      ["Consulta e exportação (PDF e CSV)", "Assinatura eletrónica certificada e integração com sistemas ERP"],
    ],
  }),

  c.h2("Intervenientes e perfis"),
  ...c.tabela({
    id: "perfis", legenda: "Perfis de utilizador.",
    cab: ["Perfil", "Papel na aplicação"], larg: [2300, 7100], primeiraColunaNegrito: true,
    linhas: [
      ["Operador", "Consulta a receita vigente da sua máquina e regista os lotes: início, conclusão ou interrupção."],
      ["Técnico de Processo", "Mantém máquinas, parâmetros e receitas, cria e submete versões e atribui versões às máquinas."],
      ["Aprovador (Qualidade)", "Revê as versões e aprova-as ou rejeita-as, pode retirá-las de uso e consulta a auditoria e os lotes."],
      ["Administrador", "Gere utilizadores e perfis, trata das máquinas e consulta a auditoria e os lotes."],
    ],
  }),
  c.p("Têm ainda interesse indireto na aplicação a direção de produção, o departamento da qualidade e os auditores externos, que ganham com a rastreabilidade."),

  c.h2("Glossário"),
  ...c.tabela({
    id: "glossario", legenda: "Termos usados neste documento.",
    cab: ["Termo", "Definição"], larg: [2300, 7100], primeiraColunaNegrito: true,
    linhas: [
      ["Receita", "Conjunto de parâmetros que define como uma máquina produz um produto."],
      ["Versão", "Forma numerada em que uma receita existe num dado momento; cada alteração faz uma nova versão. Tem um estado: rascunho, em revisão, aprovada, rejeitada ou obsoleta."],
      ["Parâmetro", "Grandeza de processo com uma unidade, por exemplo a temperatura em °C."],
      ["Valor nominal", "Valor pretendido para um parâmetro numa versão."],
      ["Limites mínimo e máximo", "Intervalo aceitável para o valor de um parâmetro numa versão. Os limites absolutos são os do próprio parâmetro, dentro dos quais qualquer versão tem de ficar."],
      ["Atribuição", "Autorização para usar uma versão aprovada numa máquina a partir de uma data."],
      ["Vigente", "Que está em uso agora: a atribuição já começou e ainda não terminou."],
      ["Execução e lote", "Produção de um lote numa máquina, com uma versão atribuída. O lote é a quantidade fabricada, identificada por um código."],
      ["Registo de auditoria", "Entrada que não se pode alterar e que guarda quem fez que ação, quando e sobre que entidade."],
      ["PLC, MES, OPC UA", "Controlador programável da máquina, sistema de execução da produção e protocolo industrial de comunicação."],
    ],
  }),

  c.h2("Relação com a versão anterior", { id: "anterior" }),
  c.p("Este trabalho refaz o de novembro de 2026, que tinha o enquadramento, os requisitos, os casos de uso, o diagrama de classes e a base de dados. O modelo de dados foi simplificado, como era pedido, mantendo duas ligações N:N, e acrescentou-se o que faltava para cumprir a grelha de avaliação."),
  ...c.tabela({
    id: "versao-anterior", legenda: "O que mudou em relação à versão de novembro.",
    cab: ["Aspeto", "Versão de novembro", "Esta versão"], larg: [2800, 3300, 3300], primeiraColunaNegrito: true,
    linhas: [
      ["Tabelas", "12", "9"],
      ["Ligações N:N", "3", "2 (versão e parâmetro; máquina e versão)"],
      ["Gatilhos e procedimentos", "23 gatilhos e 1 procedimento", "12 gatilhos e nenhum procedimento"],
      ["Casos de uso", "16", "15"],
      ["Valores efetivos e desvios por lote", "Registados", "Fora do âmbito"],
      ["Produto", "Tabela própria", "Campo de texto da receita"],
      ["Processo, protótipo, testes e Git", "Não incluídos", "Capítulos {sec:proc}, {sec:prot}, {sec:test} e {sec:git}"],
    ],
  }),
];
