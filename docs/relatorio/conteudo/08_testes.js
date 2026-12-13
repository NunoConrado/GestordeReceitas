// Capítulo 8: testes (estratégia, resultados da última execução, desempenho e limites do que se verificou).
const fs = require("fs");
const path = require("path");
const R = require("./_requisitos_dados");

const RAIZ = path.resolve(__dirname, "..", "..", "..");
const EX = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "dados", "execucao_testes.json"), "utf8"));

const milhares = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
const dec = (n, casas = 1) => n.toFixed(casas).replace(".", ",");
// permite quebrar uma linha nos sublinhados dos nomes dos testes
const quebravel = (nome) => nome.replace(/_/g, "_​");

module.exports = (c, d, L) => {
  const T = d.testes;
  const f = (nome) => T.ficheiros[nome];
  const P = d.desempenho;

  // a bateria registada tem de ser a mesma que o relatório descreve
  if (EX.total !== T.total) throw new Error(`A execução registada (${EX.total} testes) não coincide com os testes recolhidos (${T.total}). Corra extrair_dados.py --testes.`);
  if (EX.falharam || EX.codigo_de_saida) throw new Error("A última execução registada tem testes a falhar.");

  const casos = (nome) => { const x = f(R.NOMES.get(nome)).funcoes.find((y) => y.nome === nome); return x ? x.casos : 0; };
  const nBd = f("test_bd_regras.py").total, nFluxos = f("test_fluxos_app.py").total, nSeg = f("test_seguranca_app.py").total;
  const nUtil = f("test_util.py").total, nE2E = f("test_e2e_navegador.py").total;

  // ---- regras de negócio: casos na base de dados e na aplicação
  const linhasRn = R.RN.map((r) => {
    const na = { bd: 0, app: 0 };
    for (const t of r.testes) (R.NOMES.get(t) === "test_bd_regras.py" ? (na.bd += casos(t)) : (na.app += casos(t)));
    return [r.id, r.regra, { t: String(na.bd), alinhar: "centro" }, { t: String(na.app), alinhar: "centro" }];
  });
  for (const r of R.RN) if (!r.testes.length) throw new Error("Regra sem testes: " + r.id);

  const medidas = (lista) => lista.map((m) => [m.nome, { t: dec(m.mediana_ms), alinhar: "direita" }, { t: dec(m.maximo_ms), alinhar: "direita" }]);
  const nomeRnf = (id) => R.RNF.find((r) => r.id === id);

  return [
    c.h1("Testes", { id: "test" }),
    c.p(`Os testes respondem a três perguntas. As regras de negócio valem mesmo na base de dados, mesmo para quem não passe pela aplicação? A aplicação faz o que os casos de uso dizem e recusa o que o perfil não pode fazer? O sistema é seguro, utilizável e suficientemente rápido? Há ${T.total} testes automáticos, que se correm com um só comando, uma medição de desempenho com muitos dados e, no fim do capítulo, a lista do que não se conseguiu verificar.`),

    // ------------------------------------------------------------------------ estratégia
    c.h2("Estratégia", { id: "test-estrategia" }),
    c.p("Os testes organizam-se por níveis, do mais próximo dos dados ao mais próximo do utilizador. Quanto mais abaixo está uma regra, mais difícil é contorná-la, por isso as regras de negócio são testadas primeiro na base de dados.", { manter: true }),
    ...c.tabela({
      id: "tab-niveis", legenda: "Níveis de teste.",
      cab: ["Nível", "Ficheiro", "O que verifica", "Casos"], larg: [1450, 2250, 5050, 650], fonte: 17, alinhar: [null, null, null, "centro"], primeiraColunaNegrito: true,
      linhas: [
        ["Base de dados", "`test_bd_regras.py`", "A estrutura (9 tabelas, 2 ligações N:N, restrições, gatilhos e vistas), os dados de exemplo, os privilégios da conta da aplicação, as 8 consultas e cada regra de negócio, tentando violá-la diretamente em SQL e confirmando que o caminho permitido continua a funcionar.", String(nBd)],
        ["Funções de apoio", "`test_util.py`", "Formatação de números e datas, leitura de decimais com vírgula, paginação, escape dos carateres especiais do `LIKE` e validação de códigos. Não precisam de base de dados.", String(nUtil)],
        ["Fluxos da aplicação", "`test_fluxos_app.py`", "O ciclo completo da receita até ao lote, as regras vistas pela interface, o editor, as atribuições, os lotes, os cadastros, a auditoria e as exportações em CSV e em PDF. Cada ecrã usa-se como o utilizador o usaria, com pedidos HTTP.", String(nFluxos)],
        ["Segurança e permissões", "`test_seguranca_app.py`", "Autenticação, bloqueio, sessão, CSRF, cabeçalhos de segurança, a matriz de permissões (cada perfil contra cada página e ação), injeção de SQL nas pesquisas, escape do texto do utilizador e erros que não revelam detalhes internos.", String(nSeg)],
        ["Navegador", "`test_e2e_navegador.py`", "O que só se vê num navegador real (Chrome, com o Playwright): JavaScript, caixas de confirmação, política de segurança de conteúdo, tipos de letra, botões do tablet, ecrãs pequenos, tamanho da letra, contraste e foco do teclado.", String(nE2E)],
        [{ t: "Total", negrito: true }, "", "", { t: String(T.total), negrito: true }],
      ],
    }),
    c.p("As bases de dados de teste (`gesrec_teste` e `gesrec_teste_app`) criam-se de raiz a partir do script do capítulo {sec:bd}, por isso os testes nunca tocam na base de dados `gesrec`. Nos testes à base de dados, cada teste corre dentro de uma transação que se desfaz no fim, e assim nenhum teste afeta o seguinte."),
    c.p("A cobertura dos requisitos vigia-se ao gerar este documento (RNF12). O gerador lê os testes que existem no repositório e recusa-se a produzir o relatório se um requisito essencial ficar sem teste ou se a matriz do capítulo {sec:rastreabilidade} citar um teste que não existe. As tabelas deste capítulo e do anexo são lidas dos ficheiros de teste, não escritas à mão."),

    // ------------------------------------------------------------------------ regras na base de dados
    c.h2("Regras de negócio na base de dados", { id: "testes-bd" }),
    c.p("Cada regra de negócio tem pelo menos um teste que tenta violá-la e verifica que a base de dados recusa com a mensagem da regra, que começa pelo código (por exemplo «RN04: ...»). Há também testes do caminho permitido (o ciclo completo de uma versão, a edição normal de um rascunho), para garantir que as regras não recusam o que deve passar. A tabela conta os casos de teste de cada regra: na coluna «Base de dados», os que escrevem diretamente em SQL; na coluna «Aplicação», os que passam pela interface. Os nomes dos testes estão na matriz do capítulo {sec:rastreabilidade}.", { manter: true }),
    ...c.tabela({
      id: "tab-testes-rn", legenda: "Casos de teste de cada regra de negócio.",
      cab: ["Regra", "O que impõe", "Base de dados", "Aplicação"], larg: [620, 6300, 1250, 1250], fonte: 17, alinhar: ["centro"], linhas: linhasRn,
    }),
    c.p(`Os ${d.sql.testes.length} testes em SQL do script (secção {sec:testes-sql}) são a versão que se executa à mão, no MySQL Workbench, e dão exatamente as mensagens previstas. Os testes automáticos repetem-nos e acrescentam os que precisam de várias instruções seguidas.`),

    // ------------------------------------------------------------------------ resultados
    c.h2("Resultado da execução", { id: "test-resultados" }),
    c.p(`A bateria completa foi executada em ${EX.executado_em.slice(0, 10)}, às ${EX.executado_em.slice(11)}, numa instalação limpa (um ambiente virtual novo, criado a partir de \`requirements.txt\` e \`requirements-dev.txt\`), com o MySQL ${d.bd.mysql.split("-")[0]} na mesma máquina. Passaram os ${EX.passaram} testes, sem falhas nem testes ignorados, em ${dec(EX.segundos)} s. Os testes no navegador ocupam a maior parte do tempo, porque abrem o Chrome.`, { manter: true }),
    ...c.tabela({
      id: "tab-resultado", legenda: "Resultado da execução dos testes.",
      cab: ["Ficheiro", "Casos", "Passaram", "Falharam", "Tempo (s)"], larg: [3600, 1200, 1300, 1300, 1300], fonte: 18, alinhar: [null, "direita", "direita", "direita", "direita"],
      linhas: [
        ...Object.entries(EX.ficheiros).map(([nome, v]) => [`\`${nome}\``, String(v.total), String(v.total - v.falharam - v.ignorados), String(v.falharam), dec(v.segundos)]),
        [{ t: "Total", negrito: true }, { t: String(EX.total), negrito: true }, { t: String(EX.passaram), negrito: true }, { t: String(EX.falharam), negrito: true }, { t: dec(EX.segundos), negrito: true }],
      ],
    }),
    c.p("O total de tempo é o que o pytest mediu e inclui a preparação (a criação das bases de dados de teste), por isso é um pouco maior do que a soma dos ficheiros.", { tam: 20, cor: L.SUAVE }),
    c.p("Versões usadas:", { manter: true, depois: 40 }),
    ...c.tabela({
      id: "tab-ambiente", legenda: "Ambiente da execução.",
      cab: ["Componente", "Versão", "Componente", "Versão"], larg: [2200, 2500, 2200, 2500], fonte: 18,
      linhas: [
        ["Python", EX.ambiente.python, "Flask", EX.ambiente.flask],
        ["MySQL", d.bd.mysql.split("-")[0], "PyMySQL", EX.ambiente.pymysql],
        ["pytest", EX.ambiente.pytest, "bcrypt", EX.ambiente.bcrypt],
        ["Playwright", EX.ambiente.playwright, "ReportLab", EX.ambiente.reportlab],
      ],
    }),
    c.p("Para repetir: na raiz do projeto, com as variáveis `GESREC_ADMIN_USER` e `GESREC_ADMIN_PASSWORD` a indicar uma conta do MySQL que possa criar bases de dados (anexo {sec:anexo-instalar}), basta `python -m pytest tests -q`."),

    // ------------------------------------------------------------------------ desempenho
    c.h2("Desempenho", { id: "desempenho" }),
    c.p(`O RNF01 pede que as listagens e as pesquisas respondam em menos de 2 s com 10 000 versões de receita e 100 000 execuções, e o RNF02 que gravar uma versão com 50 parâmetros demore menos de 3 s. Para os verificar, o script \`scripts/medir_desempenho.py\` cria a base de dados \`gesrec_perf\` a partir do script do capítulo {sec:bd}, enche-a com dados gerados e mede o tempo das consultas e das páginas da própria aplicação. As medições foram feitas em ${P.data.slice(0, 10)} num computador com ${P.processadores} processadores, com a base de dados e a aplicação na mesma máquina.`, { manter: true }),
    ...c.tabela({
      id: "tab-volume", legenda: "Volume de dados da medição.",
      cab: ["Tabela", "Linhas", "Tabela", "Linhas"], larg: [2500, 2200, 2500, 2200], fonte: 18, alinhar: [null, "direita", null, "direita"],
      linhas: [
        ["`receita`", milhares(P.contagens.receita), "`atribuicao`", milhares(P.contagens.atribuicao)],
        ["`versao_receita`", milhares(P.contagens.versao_receita), "`execucao`", milhares(P.contagens.execucao)],
        ["`versao_parametro`", milhares(P.contagens.versao_parametro), "`auditoria`", milhares(P.contagens.auditoria)],
        ["`maquina`", milhares(P.contagens.maquina), "", ""],
      ],
    }),
    c.p("Cada operação corre uma vez para aquecer e depois sete vezes; as tabelas dão a mediana e o máximo dessas sete, em milissegundos. Os gatilhos só se retiraram para encher as tabelas depressa e voltaram a ser criados, tal como estão no script, antes de qualquer medição; as linhas inseridas respeitam as chaves estrangeiras e as restrições CHECK.", {}),
    c.p("**Consultas** (as funções da camada de serviços, com a conta `gesrec_app`):", { manter: true, depois: 40 }),
    ...c.tabela({
      id: "tab-consultas-desempenho", legenda: "Tempo das consultas, em milissegundos.",
      cab: ["Consulta", "Mediana", "Máximo"], larg: [6400, 1500, 1500], fonte: 18, alinhar: [null, "direita", "direita"], linhas: medidas(P.consultas),
    }),
    c.p("**Páginas** (pedidos completos à aplicação, com o utilizador do perfil indicado):", { manter: true, depois: 40 }),
    ...c.tabela({
      id: "tab-paginas-desempenho", legenda: "Tempo das páginas, em milissegundos.",
      cab: ["Página (perfil)", "Mediana", "Máximo"], larg: [6400, 1500, 1500], fonte: 18, alinhar: [null, "direita", "direita"], linhas: medidas(P.paginas),
    }),
    c.p(`**RNF01.** O pior tempo entre as consultas foi ${dec(P.pior_consulta_ms)} ms e entre as páginas ${dec(P.pior_pagina_ms)} ms, contra o limite de ${milhares(P.limite_rnf01_ms)} ms: cumpre, com folga. A listagem de lotes é a mais lenta porque junta seis tabelas e conta todos os lotes para a paginação. A exportação completa dos lotes, sem paginação, leu ${milhares(P.exportacao.linhas)} linhas em ${dec(P.exportacao.segundos, 2)} s.`),
    c.p(`**RNF02.** Gravar 50 parâmetros numa versão levou ${P.gravar_50_ms} ms na primeira vez e ${P.regravar_50_ms} ms ao substituir os valores, com os gatilhos ativos, e submeter a versão ${P.submeter_ms} ms, contra o limite de ${milhares(P.limite_rnf02_ms)} ms: cumpre.`),
    c.p("**Limites da medição.** São tempos do servidor, com um só utilizador de cada vez e a base de dados na mesma máquina. Não incluem a rede nem o desenho da página no navegador, e não medem muitos utilizadores em simultâneo. Num servidor diferente os números serão diferentes, por isso valem sobretudo como ordem de grandeza e como prova de que os índices fazem o seu trabalho."),

    // ------------------------------------------------------------------------ limites
    c.h2("O que não se verificou", { id: "limites" }),
    c.p("Convém dizer com clareza o que os testes e as medições não cobrem.", { manter: true, depois: 60 }),
    ...c.pontos([
      `**Navegadores.** Os testes no navegador correm só no Chrome. O Edge usa o mesmo motor, mas o Firefox não foi experimentado; por isso o ${nomeRnf("RNF10").id} (navegadores atuais) fica parcial.`,
      `**Tempo de trabalho de pessoas (${nomeRnf("RNF04").id}).** Que um Técnico de Processo crie e submeta uma versão de 10 parâmetros em menos de 5 minutos só se pode medir com utilizadores reais. Não houve tempo nem utilizadores para isso.`,
      `**Disponibilidade (${nomeRnf("RNF05").id}).** A meta de 99% durante os turnos mede-se em exploração, ao longo de semanas. Não se aplica a um protótipo.`,
      "**HTTPS (RS07).** O ambiente de desenvolvimento não tem certificado. A aplicação põe o atributo `Secure` nos cookies e o cabeçalho HSTS quando se define `GESREC_HTTPS=1`, mas não há teste automático da ligação cifrada. Numa instalação real, a cifragem faz-se à frente da aplicação, num servidor web.",
      "**Interface com leitor de códigos de barras e com o equipamento real.** O leitor funciona como um teclado, por isso o teste verifica o foco do campo, e o envio às máquinas é simulado (RI13). Não se ligou a nenhuma máquina.",
      "**Carga.** Não se mediram muitos utilizadores em simultâneo, nem o comportamento da base de dados durante meses de utilização.",
      "**Acessibilidade.** Verificaram-se o contraste do texto principal, o tamanho mínimo da letra e o foco do teclado, mas não se experimentou com leitores de ecrã nem com outras ajudas técnicas.",
    ]),
  ];
};
