// Capítulo 10: rastreabilidade. Cada requisito até aos casos de uso, às classes, às tabelas e aos testes.
// Os testes citados são validados contra os ficheiros de teste ao carregar o catálogo (ver _requisitos_dados.js).
const R = require("./_requisitos_dados");

// Título curto de cada requisito, e classes e tabelas ou vistas que o concretizam.
const RF_INFO = {
  RF01: ["Autenticar utilizadores", "Utilizador", "`utilizador`, `auditoria`"],
  RF02: ["Gerir utilizadores e perfis", "Utilizador, Perfil", "`utilizador`"],
  RF03: ["Alterar a própria palavra-passe", "Utilizador", "`utilizador`"],
  RF04: ["Limitar as funcionalidades ao perfil", "Utilizador, Perfil", "`utilizador`"],
  RF05: ["Gerir máquinas", "Maquina, EstadoMaquina", "`maquina`"],
  RF06: ["Gerir parâmetros", "Parametro", "`parametro`"],
  RF07: ["Gerir e pesquisar receitas", "Receita", "`receita`"],
  RF08: ["Definir os parâmetros de uma versão", "VersaoReceita, ValorParametro", "`versao_receita`, `versao_parametro`"],
  RF09: ["Validar valores e limites", "ValorParametro, Parametro", "`versao_parametro`, `parametro`"],
  RF10: ["Criar versão nova, com cópia", "Receita, VersaoReceita", "`versao_receita`, `versao_parametro`"],
  RF11: ["Só os rascunhos se editam", "VersaoReceita", "`versao_receita`, `versao_parametro`"],
  RF12: ["Submeter para aprovação", "VersaoReceita, EstadoVersao", "`versao_receita`"],
  RF13: ["Aprovar ou rejeitar", "VersaoReceita, Utilizador", "`versao_receita`"],
  RF14: ["Segregação de funções", "VersaoReceita, Utilizador", "`versao_receita`"],
  RF15: ["Tornar obsoleta uma versão", "VersaoReceita, Atribuicao", "`versao_receita`, `atribuicao`"],
  RF16: ["Fila de aprovações", "VersaoReceita", "`versao_receita`"],
  RF17: ["Comparar duas versões", "VersaoReceita, ValorParametro", "`vw_parametros_versao`"],
  RF18: ["Atribuir uma versão a uma máquina", "Atribuicao", "`atribuicao`"],
  RF19: ["Revogar uma atribuição", "Atribuicao", "`atribuicao`"],
  RF20: ["Consultar a receita vigente", "Maquina, Atribuicao, ValorParametro", "`vw_receitas_vigentes`, `vw_parametros_versao`"],
  RF21: ["Iniciar um lote", "Execucao", "`execucao`"],
  RF22: ["Concluir ou interromper um lote", "Execucao, EstadoExecucao", "`execucao`"],
  RF23: ["Listar e filtrar lotes", "Execucao", "`execucao`"],
  RF24: ["Consultar a auditoria", "RegistoAuditoria", "`auditoria`"],
  RF25: ["Histórico de versões de uma receita", "Receita, VersaoReceita", "`versao_receita`"],
  RF26: ["Registar a auditoria", "RegistoAuditoria", "`auditoria`"],
  RF27: ["Rastreabilidade de um lote", "Execucao, Atribuicao", "`vw_rastreabilidade_lote`"],
  RF28: ["Exportar para CSV", "—", "`vw_parametros_versao`, `execucao`, `auditoria`"],
  RF29: ["Exportar para PDF", "—", "`vw_parametros_versao`, `vw_rastreabilidade_lote`"],
};

const RN_TITULO = {
  RN01: "Transições de estado da versão", RN02: "Só os rascunhos se editam", RN03: "Número e identidade da versão", RN04: "Criador diferente do aprovador",
  RN05: "Comentário e motivo obrigatórios", RN06: "Submeter exige parâmetros", RN07: "Mínimo ≤ nominal ≤ máximo", RN08: "Parâmetro uma só vez por versão",
  RN09: "Versões aprovadas em máquinas ativas", RN10: "Uma atribuição em aberto por máquina e receita", RN11: "Obsolescência termina atribuições", RN12: "Condições para iniciar um lote",
  RN13: "Lote terminado não se altera", RN14: "Código de lote único", RN15: "A auditoria só se insere", RN16: "Desativar em vez de apagar",
};

const RS_TITULO = {
  RS01: "Autenticação obrigatória", RS02: "Palavras-passe com bcrypt", RS03: "Política de palavra-passe e bloqueio", RS04: "Permissões verificadas no servidor",
  RS05: "Segregação de funções", RS06: "Sessão com expiração", RS07: "Comunicação cifrada (HTTPS)", RS08: "Proteção contra injeção de SQL",
  RS09: "Privilégios mínimos", RS10: "Dados que não se alteram", RS11: "Eventos auditados", RS12: "Proteção de dados pessoais",
  RS13: "Proteção contra CSRF", RS14: "Cabeçalhos de segurança e CSP", RS15: "Injeção de fórmulas nos CSV", RS16: "Tamanho dos pedidos e erros",
};

// permite quebrar uma linha nos sublinhados dos nomes dos testes
const nomesDeTestes = (lista) => lista.map((t) => `\`${t.replace(/_/g, "_​")}\``);

module.exports = (c, d, L) => {
  // ---- tudo o que o catálogo tem de ter mapeado
  for (const r of R.RF) if (!RF_INFO[r.id]) throw new Error("RF sem classes e tabelas na matriz: " + r.id);
  for (const r of R.RN) if (!RN_TITULO[r.id]) throw new Error("RN sem título: " + r.id);
  for (const r of R.RS) if (!RS_TITULO[r.id]) throw new Error("RS sem título: " + r.id);
  const semTeste = R.RF.filter((r) => r.prio === "E" && !r.testes.length).map((r) => r.id);
  if (semTeste.length) throw new Error("Requisitos funcionais essenciais sem teste: " + semTeste.join(", "));

  const comTeste = (lista) => lista.filter((r) => r.testes.length).length;
  const nRnfTestado = R.RNF.filter((r) => r.estado === "testado").length;
  const nRnfMedido = R.RNF.filter((r) => r.estado === "medido").length;
  const nRnfParcial = R.RNF.filter((r) => r.estado === "parcial").length;
  const nRnfPor = R.RNF.filter((r) => r.estado === "por verificar").length;
  const rsSem = R.RS.filter((r) => !r.testes.length).map((r) => r.id);
  if (rsSem.join() !== "RS07") throw new Error("O texto da cobertura supõe que só o RS07 não tem teste, mas faltam testes a: " + rsSem.join(", "));
  const nCasos = (lista) => { const s = new Set(); for (const r of lista) for (const t of r.testes) s.add(t); return s.size; };

  const traco = { t: "—", alinhar: "centro", cor: L.SUAVE };
  const nSim = (n) => ({ t: String(n), alinhar: "centro" });

  return [
    c.h1("Rastreabilidade", { id: "rastreabilidade" }),
    c.p("A rastreabilidade mostra que nenhum requisito ficou no ar e que nenhum teste existe sem razão. Segue cada requisito até aos casos de uso (capítulo {sec:uc}), às classes (capítulo {sec:cls}), às tabelas e vistas da base de dados (capítulo {sec:bd}) e aos testes (capítulo {sec:test}). O catálogo de requisitos e as ligações às classes e às tabelas foram escritos à mão, mas o gerador deste documento confirma duas coisas: que cada teste citado existe nos ficheiros de teste e que cada requisito funcional essencial tem pelo menos um teste. Se uma das duas falhar, o relatório não se gera.", {}),

    c.h2("Cobertura em números", { id: "rast-cobertura" }),
    ...c.tabela({
      id: "tab-cobertura", legenda: "Cobertura dos requisitos.",
      cab: ["Tipo de requisito", "Total", "Com teste automático", "Medido", "Parcial", "Por verificar"], larg: [3300, 900, 1600, 1000, 1000, 1400], fonte: 18, alinhar: [null, "centro", "centro", "centro", "centro", "centro"],
      linhas: [
        ["Funcionais (RF)", nSim(R.RF.length), nSim(comTeste(R.RF)), traco, traco, traco],
        ["Regras de negócio (RN)", nSim(R.RN.length), nSim(comTeste(R.RN)), traco, traco, traco],
        ["Segurança (RS)", nSim(R.RS.length), nSim(comTeste(R.RS)), traco, traco, { t: `${rsSem.length} (${rsSem.join(", ")})`, alinhar: "centro" }],
        ["Interface (RI)", nSim(R.RI.length), nSim(comTeste(R.RI)), traco, traco, nSim(R.RI.length - comTeste(R.RI))],
        ["Não funcionais (RNF)", nSim(R.RNF.length), nSim(nRnfTestado), nSim(nRnfMedido), nSim(nRnfParcial), nSim(nRnfPor)],
      ],
    }),
    c.p(`Os ${R.RF.length} requisitos funcionais e as ${R.RN.length} regras de negócio têm testes. Em segurança falta o ${rsSem.join(", ")} (HTTPS), que o ambiente de desenvolvimento não permite testar. Dos requisitos não funcionais, ${nRnfTestado} estão testados, ${nRnfMedido} medidos, ${nRnfParcial} parcial e ${nRnfPor} por verificar, tudo explicado na secção {sec:limites}. No total, os requisitos citam ${nCasos([...R.RF, ...R.RN, ...R.RS, ...R.RI, ...R.RNF])} testes diferentes dos ${Object.values(R.T.ficheiros).reduce((a, f) => a + f.funcoes.length, 0)} que existem; os restantes verificam pormenores que não correspondem a um requisito isolado (anexo {sec:anexo-testes}).`),

    // ---------------------------------------------------------------------- matrizes em paisagem
    c.paisagem(() => [
      c.h2("Requisitos funcionais", { id: "rast-rf" }),
      c.p("Cada requisito funcional com os casos de uso, as classes, as tabelas e vistas e os testes que o verificam. A prioridade é E (essencial), I (importante) ou D (desejável).", { manter: true, depois: 60 }),
      ...c.tabela({
        id: "tab-rast-rf", legenda: "De cada requisito funcional aos testes.",
        cab: ["ID", "Requisito", "Prio.", "Casos de uso", "Classes", "Tabelas e vistas", "Testes"], larg: [600, 2450, 640, 1000, 2100, 2500, 5500], fonte: 16, alinhar: ["centro", null, "centro", "centro"],
        linhas: R.RF.map((r) => [r.id, RF_INFO[r.id][0], r.prio, r.uc, RF_INFO[r.id][1], RF_INFO[r.id][2], nomesDeTestes(r.testes)]),
      }),

      c.h2("Regras de negócio", { id: "rast-rn" }),
      c.p("Cada regra com o que a impõe na base de dados e os testes que tentam violá-la. O texto completo de cada regra está na secção {sec:rn}.", { manter: true, depois: 60 }),
      ...c.tabela({
        id: "tab-rast-rn", legenda: "De cada regra de negócio aos testes.",
        cab: ["ID", "Regra", "Onde é imposta", "Testes"], larg: [600, 2700, 4800, 6700], fonte: 16, alinhar: ["centro"],
        linhas: R.RN.map((r) => [r.id, RN_TITULO[r.id], r.onde, nomesDeTestes(r.testes)]),
      }),

      c.h2("Requisitos de segurança", { id: "rast-rs" }),
      c.p("Cada requisito de segurança com o mecanismo que o cumpre e os testes que o verificam.", { manter: true, depois: 60 }),
      ...c.tabela({
        id: "tab-rast-rs", legenda: "De cada requisito de segurança aos testes.",
        cab: ["ID", "Requisito", "Como se cumpre", "Testes"], larg: [600, 2700, 4800, 6700], fonte: 16, alinhar: ["centro"],
        linhas: R.RS.map((r) => [r.id, RS_TITULO[r.id], r.mec + (r.nota ? ` ${r.nota}` : ""), r.testes.length ? nomesDeTestes(r.testes) : "Sem teste automático (secção {sec:limites})."]),
      }),

      c.h2("Requisitos de interface e não funcionais", { id: "rast-ri-rnf" }),
      c.p("Os requisitos de interface (RI01 a RI13) estão ligados aos ecrãs e aos testes na secção {sec:prot-ri}. Os não funcionais têm na secção {sec:rnf} o estado de cada um e, nas secções {sec:test-resultados} e {sec:desempenho}, os resultados que os sustentam.", {}),
    ]),
  ];
};
