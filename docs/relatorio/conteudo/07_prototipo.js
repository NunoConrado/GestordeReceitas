// Capítulo 7: mockups (wireframes) e protótipo funcional.
const fs = require("fs");
const path = require("path");
const R = require("./_requisitos_dados");

const RAIZ = path.resolve(__dirname, "..", "..", "..");

// Capturas do protótipo em funcionamento (docs/capturas): ficheiro, legenda e, se for preciso, a altura máxima.
const CAPTURAS = [
  ["01-entrar", "Entrada na aplicação (UC01)."],
  ["02-painel-tecnico", "Início do Técnico de Processo: números, rascunhos por acabar, versões rejeitadas e máquinas sem receita."],
  ["03-receitas", "Lista de receitas, com pesquisa e filtro pelo estado das versões (UC05)."],
  ["04-receita-detalhe", "Uma receita e o histórico das suas versões (UC05)."],
  ["05-versao-aprovada", "Ficha de uma versão aprovada, com o painel «Retirar de uso» (UC09)."],
  ["06-editor-versao", "Editor de parâmetros de uma versão em rascunho (UC06)."],
  ["07-editor-validacao", "O mesmo editor com um valor nominal fora da faixa: o erro aparece junto à linha, na hora (UC06)."],
  ["08-comparar-versoes", "Comparação das versões 2 e 3 da receita REC-001 (UC13)."],
  ["09-versao-rejeitada", "Versão rejeitada, com o comentário de quem a rejeitou (UC08)."],
  ["10-parametros", "Catálogo de parâmetros (UC04)."],
  ["11-atribuicoes", "Atribuições de receitas às máquinas (UC10)."],
  ["12-envio-simulado", "Envio simulado da versão às máquinas (parte de cima da página): a mensagem que seguiria para a INJ-01; a da INJ-02 vem a seguir, no mesmo formato (UC10).", 700],
  ["13-painel-aprovador", "Início do Aprovador."],
  ["14-aprovacoes", "Fila de aprovações (UC08)."],
  ["15-decisao-versao", "Decisão sobre uma versão em revisão: aprovar ou rejeitar, com comentário (UC08)."],
  ["16-confirmar-rejeicao", "Caixa de confirmação antes de rejeitar (UC08)."],
  ["17-lotes", "Lista de lotes, com pesquisa e filtros (UC14)."],
  ["18-rastreabilidade-lote", "Rastreabilidade de um lote: máquina, versão, aprovador e valores usados (UC14)."],
  ["19-operador-maquinas", "Operador: escolha da máquina (UC11)."],
  ["20-operador-receita", "Operador: receita vigente da INJ-02, com os valores em destaque, e abertura de lote (parte de cima da página; abaixo vem a segunda receita da máquina) (UC11, UC12).", 620],
  ["21-operador-tablet", "Ecrã do Operador num tablet, com 1024 × 768 píxeis (UC11, UC12)."],
  ["22-versao-telemovel", "Ficha de uma versão num telemóvel, com 390 píxeis de largura.", 430],
  ["23-auditoria", "Auditoria, com filtros (UC14)."],
  ["24-utilizadores", "Utilizadores, vistos pelo Administrador (UC02)."],
  ["25-maquinas", "Máquinas (UC03)."],
];

// Onde se vê cada requisito de interface. O texto de cada requisito vem do catálogo do capítulo 3.
const ONDE_RI = {
  RI01: "Capturas 21 e 22. A folha de estilos tem um ponto de quebra aos 860 px de largura.",
  RI02: "Capturas 02, 13 e 24: cada perfil tem o seu menu.",
  RI03: "Wireframes 09 e 10; capturas 19, 20 e 21. Botões com pelo menos 44 px de altura e a faixa do mínimo ao máximo.",
  RI04: "Wireframe 05; captura 07.",
  RI05: "Capturas 03, 05, 11 e 17: os estados são selos com texto e cor.",
  RI06: "Wireframe 07; captura 16: caixa de confirmação.",
  RI07: "Captura 07: mensagem em português, junto ao que há a corrigir.",
  RI08: "Wireframe 06; captura 08.",
  RI09: "Wireframes 03 e 12; capturas 03, 17 e 23.",
  RI10: "Em toda a aplicação: letra de pelo menos 14 px, contraste verificado por teste, foco visível e ligação para saltar para o conteúdo.",
  RI11: "Wireframe 10; captura 20: o campo do código do lote tem o foco ao abrir o ecrã.",
  RI12: "Botões «Exportar CSV» e «Ficha em PDF»; capturas 05, 17 e 23.",
  RI13: "Captura 12: página «Envio às máquinas (simulado)», com a mensagem que seguiria para cada máquina.",
};

const numero = (f) => f.slice(0, 2);
const milhares = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0");

module.exports = (c, d, L) => {
  const w = d.wireframes;
  const nRotas = fs.readdirSync(path.join(RAIZ, "gesrec", "vistas")).filter((f) => f.endsWith(".py"))
    .reduce((a, f) => a + (fs.readFileSync(path.join(RAIZ, "gesrec", "vistas", f), "utf8").match(/\.route\(/g) || []).length, 0);
  const nModelos = fs.readdirSync(path.join(RAIZ, "gesrec", "templates")).filter((f) => f.endsWith(".html")).length;
  const nTestesE2E = d.testes.ficheiros["test_e2e_navegador.py"].total;

  // as capturas e os wireframes têm de existir, e os que o catálogo cita têm de estar nesta lista
  for (const [f] of CAPTURAS) if (!fs.existsSync(path.join(RAIZ, "docs", "capturas", f + ".png"))) throw new Error("Captura em falta: " + f);
  for (const x of w) if (!fs.existsSync(path.join(RAIZ, "docs", "mockups", "png", x.ficheiro + ".png"))) throw new Error("Wireframe em falta: " + x.ficheiro);
  for (const r of R.RI) if (!ONDE_RI[r.id]) throw new Error("Falta dizer onde se vê " + r.id);

  const blocoWireframe = (x) => [
    c.p(`**Wireframe ${x.titulo}** ${x.resumo}`, { manter: true, antes: 120, depois: 40 }),
    ...c.figura(`docs/mockups/png/${x.ficheiro}.png`, {
      legenda: `Wireframe ${x.titulo.replace(/\.$/, "")}. Casos de uso: ${x.ucs}. Requisitos: ${x.requisitos}.${x.regras ? ` Regras: ${x.regras}.` : ""}`,
      alt: `Wireframe do ecrã «${x.titulo.slice(4)}»`, alturaPx: 520,
    }),
    ...c.numerada(x.notas, 20),
  ];

  const blocoCaptura = ([f, legenda, alt]) => c.figura(`docs/capturas/${f}.png`, {
    legenda: `Captura ${numero(f)}. ${legenda}`, alt: `Captura de ecrã: ${legenda}`, alturaPx: alt || 470,
  });

  return [
    c.h1("Protótipo e mockups", { id: "prot" }),
    c.p("Este capítulo mostra os ecrãs do sistema de duas maneiras. Os **mockups** são wireframes de baixa fidelidade: desenham o que cada ecrã deve ter e porquê, sem se prenderem ao aspeto final. O **protótipo funcional** é a aplicação a correr sobre a base de dados do capítulo {sec:bd}, com os dados de exemplo e todas as regras de negócio a funcionar. As capturas de ecrã mostram o protótipo.", {}),

    // -------------------------------------------------------------------------- o que se entrega
    c.h2("O que se entrega", { id: "prot-entrega" }),
    ...c.tabela({
      id: "tab-prot-entrega", legenda: "Mockups, protótipo e capturas.",
      cab: ["Peça", "Onde está", "O que é"], larg: [1500, 2300, 5600], fonte: 18, primeiraColunaNegrito: true,
      linhas: [
        ["Mockups", "`docs/mockups/`", `${w.length} wireframes (14 ecrãs, com as duas vistas de tablet do Operador), em HTML e em PNG, com anotações numeradas e os dados de exemplo da base de dados. O ficheiro \`index.html\` é uma galeria. Geram-se com \`gerar_mockups.py\`.`],
        ["Protótipo funcional", "`gesrec/`, `run.py`", `Aplicação web em Python, com Flask, ligada ao MySQL. Tem ${nRotas} rotas, ${nModelos} modelos HTML e os quatro perfis, e aplica no servidor as permissões de cada perfil.`],
        ["Capturas de ecrã", "`docs/capturas/`", `${CAPTURAS.length} capturas do protótipo a funcionar, tiradas por \`scripts/capturar_ecras.py\` sobre os dados de exemplo. O script não altera dados.`],
        ["Base de dados", "`db/gesrec_schema.sql`", "O script do capítulo {sec:bd}, que o protótipo usa sem alterações."],
      ],
    }),
    c.p("Um wireframe diz o que o ecrã deve ter; o protótipo concretiza-o e pode diferir nos pormenores de aspeto (cores, tipos de letra, espaçamentos) e no texto de alguns botões. Os 14 wireframes cobrem os ecrãs principais de cada perfil. As páginas de máquinas, de parâmetros e de conta seguem o desenho já mostrado para os utilizadores e só aparecem como capturas. O protótipo acrescenta ainda o que um desenho não mostra bem: as exportações em CSV e em PDF, o envio simulado às máquinas e o registo de auditoria."),

    // -------------------------------------------------------------------------- mockups
    c.h2("Mockups", { id: "prot-wire" }),
    c.p("Cada wireframe leva o resumo do que mostra, os casos de uso, requisitos e regras a que responde, e uma lista de anotações. Os números das anotações são os mesmos que se vêem sobre o desenho. Os valores usados (receitas, parâmetros, máquinas, lotes e datas) são os dos dados de exemplo do capítulo {sec:bd}, para que os desenhos e o protótipo mostrem a mesma coisa.", {}),
    ...w.flatMap(blocoWireframe),

    // -------------------------------------------------------------------------- protótipo
    c.h2("Protótipo funcional", { id: "prot-app" }),
    c.p(`A aplicação segue uma arquitetura em camadas, com a lógica separada do aspeto e do acesso aos dados. Tem ${nRotas} rotas, ${nModelos} modelos HTML e cerca de ${d.metricas.python_aplicacao.toLocaleString("pt-PT").replace(/\s/g, " ")} linhas de Python.`, { manter: true }),
    ...c.tabela({
      id: "tab-camadas", legenda: "Camadas da aplicação.",
      cab: ["Camada", "Onde está", "O que faz"], larg: [1500, 2600, 5300], fonte: 18, primeiraColunaNegrito: true,
      linhas: [
        ["Vistas", "`gesrec/vistas/`", "Cinco módulos (acesso, cadastros, receitas, produção e consultas). Recebem o pedido, verificam o perfil e o código contra pedidos forjados (CSRF), chamam os serviços e escolhem o modelo HTML."],
        ["Serviços", "`gesrec/servicos/`", "A lógica da aplicação: receitas e versões, produção, cadastros, contas, auditoria e exportações. As operações que gravam correm numa transação e deixam registo na auditoria."],
        ["Dados", "`gesrec/db.py`", "A ligação ao MySQL com a conta `gesrec_app` e a função de transação. Todas as consultas levam os valores como parâmetros, nunca colados ao texto SQL."],
        ["Segurança", "`gesrec/seguranca.py`", "Início de sessão, bloqueio por tentativas falhadas, expiração da sessão, resumo bcrypt das palavras-passe, código CSRF e a matriz de permissões por perfil."],
        ["Modelos e estáticos", "`gesrec/templates/`, `gesrec/static/`", "Páginas em Jinja2, uma folha de estilos e um ficheiro de JavaScript pequeno (editor e caixas de confirmação). Os tipos de letra vêm incluídos, para funcionar sem Internet."],
      ],
    }),
    c.p("As regras de negócio não estão só na aplicação. A aplicação trata o que depende de ações do utilizador e as mensagens; a base de dados impõe as regras sobre os dados (capítulo {sec:bd}). Por isso uma mensagem de erro como «RN04: quem cria a versão não a pode aprovar» vem da própria base de dados e a aplicação limita-se a mostrá-la.", {}),
    c.p("Cada perfil vê um menu só com o que pode usar, e o servidor volta a verificar a permissão em cada pedido (RS04).", { manter: true, depois: 60 }),
    ...c.tabela({
      id: "tab-menus", legenda: "Menu de cada perfil.",
      cab: ["Perfil", "Menu", "Pode"], larg: [1900, 3600, 3900], fonte: 18, primeiraColunaNegrito: true,
      linhas: [
        ["Operador", "Início, Receita da máquina, Os meus lotes", "Ver a receita vigente de cada máquina e abrir, concluir e interromper lotes."],
        ["Técnico de Processo", "Início, Receitas, Atribuições, Máquinas, Parâmetros", "Criar receitas e versões, editar rascunhos, submeter, atribuir às máquinas e manter máquinas e parâmetros."],
        ["Aprovador (Qualidade)", "Início, Aprovações, Receitas, Lotes, Auditoria", "Aprovar ou rejeitar versões, torná-las obsoletas, comparar versões e consultar lotes e auditoria."],
        ["Administrador", "Início, Utilizadores, Máquinas, Lotes, Auditoria", "Gerir utilizadores e máquinas e consultar lotes e auditoria."],
      ],
    }),

    // -------------------------------------------------------------------------- requisitos de interface
    c.h2("Requisitos de interface no protótipo", { id: "prot-ri" }),
    c.p("A tabela diz onde se vê cada requisito de interface do capítulo {sec:ri} e quantos testes automáticos o verificam. Os testes de interface correm num navegador real (Chrome), com a aplicação em funcionamento.", { manter: true }),
    ...c.tabela({
      id: "tab-ri-onde", legenda: "Onde se vê cada requisito de interface.",
      cab: ["ID", "Requisito", "Onde se vê", "Testes"], larg: [600, 3500, 4300, 800], fonte: 17, alinhar: ["centro", null, null, "centro"],
      linhas: R.RI.map((r) => [r.id, r.texto, ONDE_RI[r.id], String(r.testes.length)]),
    }),

    // -------------------------------------------------------------------------- capturas
    c.h2("Capturas do protótipo", { id: "prot-capt" }),
    c.p(`As ${CAPTURAS.length} capturas seguintes mostram o protótipo a funcionar sobre os dados de exemplo. Os números são os que os casos de uso do capítulo {sec:uc} citam. As capturas 12 e 20 são páginas compridas, por isso aparecem reduzidas; os ficheiros originais estão em \`docs/capturas/\`. A captura 21 mostra o ecrã do Operador num tablet e a 22 uma ficha de versão num telemóvel, para ver o desenho a adaptar-se ao tamanho do ecrã.`, {}),
    ...CAPTURAS.flatMap(blocoCaptura),
  ];
};
