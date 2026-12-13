// Capítulo 6: base de dados (modelo ER, dicionário de dados, ligações N:N, restrições, gatilhos, vistas,
// privilégios, dados de exemplo, consultas, testes SQL e instruções para o MySQL Workbench).
const fs = require("fs");
const path = require("path");

const RAIZ = path.resolve(__dirname, "..", "..", "..");
const SCRIPT = fs.readFileSync(path.join(RAIZ, "db", "gesrec_schema.sql"), "utf8");
const EXEC = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "dados", "execucao_sql.json"), "utf8"));

// -------------------------------------------------------------------------------------- texto escrito à mão
// O relatório recusa-se a compilar se faltar a descrição de uma coluna, de um CHECK, de um gatilho ou de uma vista.
const ORDEM = ["utilizador", "maquina", "parametro", "receita", "versao_receita", "versao_parametro", "atribuicao", "execucao", "auditoria"];

const PROPOSITO = {
  utilizador: "Quem usa a aplicação, com o perfil que define o que pode fazer. Guarda o resumo da palavra-passe e os dados do bloqueio por tentativas falhadas.",
  maquina: "As máquinas onde se produz. Só as máquinas ativas recebem atribuições e lotes.",
  parametro: "Catálogo dos parâmetros de processo, com a unidade e, se houver, os limites absolutos dentro dos quais qualquer versão tem de ficar.",
  receita: "As receitas. O produto fabricado é um campo de texto. Cada receita tem as suas versões.",
  versao_receita: "As versões de cada receita, com o estado, quem criou, quem decidiu e o motivo de uma rejeição ou de uma obsolescência. É a tabela com mais regras.",
  versao_parametro: "**Tabela de ligação N:N** entre versões e parâmetros: os valores de cada parâmetro numa versão.",
  atribuicao: "**Tabela de ligação N:N** entre máquinas e versões: o período em que uma versão aprovada vigora numa máquina.",
  execucao: "A produção de cada lote, ao abrigo de uma atribuição.",
  auditoria: "O registo de quem fez o quê e quando. Só se insere.",
};

const DESC = {
  utilizador: {
    id_utilizador: "Identificador, gerado pela base de dados.",
    nome: "Nome completo.",
    username: "Nome para entrar na aplicação; único, com pelo menos 3 caracteres.",
    email: "E-mail; único.",
    password_hash: "Resumo bcrypt da palavra-passe. Nunca se guarda a palavra-passe (RS02).",
    perfil: "`OPERADOR`, `TECNICO`, `APROVADOR` ou `ADMIN`.",
    ativo: "Conta ativa. As contas desativam-se, não se apagam (RN16).",
    tentativas_falhadas: "Falhas de autenticação seguidas (RS03).",
    bloqueado_ate: "Até quando a conta está bloqueada; vazio se não estiver.",
    criado_em: "Data e hora de criação da conta.",
  },
  maquina: {
    id_maquina: "Identificador.",
    codigo: "Código da máquina, por exemplo `INJ-01`; único.",
    designacao: "Designação, por exemplo «Injetora 1 (150 t)».",
    tipo: "Tipo de máquina (injetora, extrusora, estufa).",
    localizacao: "Onde está na fábrica; opcional.",
    estado: "`ATIVA` (por omissão), `EM_MANUTENCAO` ou `INATIVA` (RN09, RN12).",
  },
  parametro: {
    id_parametro: "Identificador.",
    nome: "Nome do parâmetro, por exemplo «Temperatura do cilindro»; único.",
    unidade: "Unidade de medida (°C, bar, s, mm/s, min).",
    limite_abs_min: "Limite absoluto mínimo; opcional. Nenhuma versão pode ter valores abaixo dele (RN07).",
    limite_abs_max: "Limite absoluto máximo; opcional.",
    ativo: "Parâmetro ativo. Um parâmetro desativado não entra em versões novas (RN16).",
  },
  receita: {
    id_receita: "Identificador.",
    codigo: "Código da receita, por exemplo `REC-001`; único.",
    nome: "Nome da receita.",
    produto: "Produto que a receita fabrica, em texto.",
    descricao: "Descrição; opcional.",
    ativo: "Receita ativa. Desativa-se em vez de se apagar (RN16).",
    criada_em: "Data e hora de criação.",
  },
  versao_receita: {
    id_versao: "Identificador.",
    id_receita: "Receita a que a versão pertence.",
    numero_versao: "Número sequencial dentro da receita (1, 2, 3, …), dado por um gatilho (RN03).",
    estado: "`RASCUNHO` (por omissão), `EM_REVISAO`, `APROVADA`, `REJEITADA` ou `OBSOLETA` (RN01).",
    notas: "Notas de quem cria a versão; opcional.",
    id_criador: "Quem criou a versão.",
    criada_em: "Data e hora de criação.",
    submetida_em: "Quando foi submetida; preenchida por gatilho.",
    id_aprovador: "Quem aprovou ou rejeitou; tem de ser diferente do criador (RN04). Vazio até à decisão.",
    decidida_em: "Quando se decidiu; preenchida por gatilho.",
    comentario_decisao: "Comentário da decisão; obrigatório na rejeição (RN05).",
    obsoleta_em: "Quando passou a obsoleta; preenchida por gatilho.",
    motivo_obsolescencia: "Motivo; obrigatório quando a versão é obsoleta (RN05).",
  },
  versao_parametro: {
    id_versao: "Versão. Faz parte da chave primária.",
    id_parametro: "Parâmetro. Faz parte da chave primária, por isso um parâmetro só aparece uma vez por versão (RN08).",
    valor_nominal: "Valor pretendido.",
    valor_min: "Mínimo aceitável.",
    valor_max: "Máximo aceitável. Tem de se verificar mínimo ≤ nominal ≤ máximo (RN07).",
  },
  atribuicao: {
    id_atribuicao: "Identificador. Permite várias atribuições da mesma versão à mesma máquina ao longo do tempo.",
    id_maquina: "Máquina.",
    id_versao: "Versão atribuída; tem de estar aprovada (RN09).",
    id_atribuidor: "Quem fez a atribuição.",
    data_inicio: "Quando passa a vigorar; por omissão, o momento da atribuição.",
    data_fim: "Quando termina; vazio enquanto a atribuição está em aberto (RN11).",
  },
  execucao: {
    id_execucao: "Identificador.",
    codigo_lote: "Código do lote; único (RN14).",
    id_atribuicao: "Atribuição (máquina e versão) ao abrigo da qual se produz o lote (RN12).",
    id_operador: "Operador que iniciou o lote.",
    inicio: "Início; por omissão, o momento do registo.",
    fim: "Fim; vazio enquanto o lote está em curso (RN13).",
    estado: "`EM_CURSO` (por omissão), `CONCLUIDA` ou `INTERROMPIDA`.",
    quantidade: "Peças produzidas; obrigatória ao concluir (RN13).",
    observacoes: "Observações; guarda o motivo quando o lote é interrompido.",
  },
  auditoria: {
    id_auditoria: "Identificador. É um inteiro grande, porque a tabela cresce sempre.",
    quando: "Data e hora do registo.",
    id_utilizador: "Quem fez a ação; vazio quando não há utilizador identificado.",
    acao: "Ação feita, por exemplo `APROVAR` ou `LOGIN`.",
    entidade: "Tipo de objeto afetado, por exemplo `VERSAO`.",
    id_entidade: "Identificador do objeto afetado; opcional.",
    detalhe: "Texto curto com mais pormenor; opcional.",
  },
};

const CHECKS = {
  ck_atribuicao_datas: ["A data de fim não é anterior à data de início.", "RN11"],
  ck_execucao_datas: ["O fim do lote não é anterior ao início.", "RN13"],
  ck_execucao_quantidade: ["Um lote concluído tem a quantidade preenchida.", "RN13"],
  ck_rn13_fim_consistente: ["Um lote em curso não tem data de fim; um lote terminado tem.", "RN13"],
  ck_parametro_limites: ["O limite absoluto mínimo não é maior do que o máximo.", "RN07"],
  ck_utilizador_username: ["O nome de utilizador tem pelo menos 3 caracteres.", "RS03"],
  ck_rn07_min_nominal_max: ["mínimo ≤ nominal ≤ máximo em cada parâmetro de uma versão.", "RN07"],
  ck_rn01_decisao_com_aprovador: ["Só as versões aprovadas, rejeitadas ou obsoletas têm aprovador; as outras não.", "RN01"],
  ck_rn03_numero_positivo: ["O número da versão é pelo menos 1.", "RN03"],
  ck_rn04_criador_diferente_aprovador: ["O aprovador não é quem criou a versão.", "RN04"],
  ck_rn05_obsolescencia_com_motivo: ["Uma versão obsoleta tem motivo.", "RN05"],
  ck_rn05_rejeicao_com_comentario: ["Uma versão rejeitada tem comentário.", "RN05"],
};

const GATILHOS = {
  trg_versao_receita_bi: ["RN01, RN03", "Força o estado «Rascunho», limpa os campos da decisão e dá à versão o número seguinte da receita."],
  trg_versao_receita_bu: ["RN01, RN02, RN03, RN06", "Só deixa passar as transições permitidas; fora do rascunho nada se altera; receita, número e criador ficam fixos; submeter exige pelo menos um parâmetro; preenche as datas da submissão, da decisão e da obsolescência."],
  trg_versao_receita_au: ["RN11", "Quando a versão passa a obsoleta, termina as atribuições que estavam em aberto."],
  trg_versao_parametro_bi: ["RN02, RN07, RN16", "Só aceita parâmetros numa versão em rascunho, parâmetros ativos e valores dentro dos limites absolutos."],
  trg_versao_parametro_bu: ["RN02, RN07, RN08", "Só altera linhas de versões em rascunho, não deixa mudar a versão nem o parâmetro de uma linha e confere os limites absolutos."],
  trg_versao_parametro_bd: ["RN02", "Só deixa retirar parâmetros de uma versão em rascunho."],
  trg_atribuicao_bi: ["RN09, RN10", "Só aceita versões aprovadas e máquinas ativas e recusa uma segunda atribuição em aberto da mesma receita na mesma máquina."],
  trg_atribuicao_bu: ["RN11", "Depois de criada, a atribuição só se pode terminar."],
  trg_execucao_bi: ["RN12", "O lote começa sempre em curso, com uma atribuição vigente de uma versão aprovada, numa máquina ativa e sem outro lote em curso."],
  trg_execucao_bu: ["RN13", "Um lote terminado não se altera; o código, a atribuição, o operador e o início ficam fixos; preenche a data de fim ao terminar."],
  trg_auditoria_bu: ["RN15", "Recusa alterar registos de auditoria."],
  trg_auditoria_bd: ["RN15", "Recusa apagar registos de auditoria."],
};

const VISTAS = {
  vw_parametros_versao: ["Os parâmetros de cada versão, com a receita, o número da versão, a unidade e o valor nominal, o mínimo e o máximo.", "UC11 e UC13; consultas Q2 e Q4"],
  vw_receitas_vigentes: ["A receita e a versão que vigoram em cada máquina neste momento: a atribuição já começou e ainda não terminou.", "UC11; consultas Q1, Q2 e Q7"],
  vw_rastreabilidade_lote: ["Cada lote com a máquina, a receita, a versão, o operador, o aprovador e os parâmetros da versão usada.", "UC14; consulta Q5"],
};

const NOTAS_CONSULTAS = {
  Q1: "Usa a vista `vw_receitas_vigentes`, que já só tem as atribuições em vigor.",
  Q2: "Junta duas vistas: a das atribuições em vigor e a dos parâmetros de uma versão. É a consulta que mostra ao Operador a receita da máquina.",
  Q3: "Junta quatro tabelas. O aprovador entra por `LEFT JOIN`, porque uma versão ainda não decidida não tem aprovador.",
  Q4: "Compara duas versões com expressões de tabela comuns (`WITH`) e `UNION ALL`: assinala os parâmetros alterados, retirados e acrescentados.",
  Q5: "Usa a vista `vw_rastreabilidade_lote`: para um lote, a máquina, a versão, quem a aprovou e os valores em vigor.",
  Q6: "Agrega os lotes por receita e versão (`GROUP BY`), com o número de execuções e de peças.",
  Q7: "Máquinas ativas sem receita vigente, com `NOT EXISTS`.",
  Q8: "A história das versões na auditoria, por ordem cronológica.",
};

// -------------------------------------------------------------------------------------- ajudantes
const tipoBonito = (t) => (t.startsWith("enum") ? "ENUM" : t.toUpperCase().replace("TINYINT(1)", "BOOLEAN"));
const nomeMomento = { BEFORE: "Antes de", AFTER: "Depois de" };
const nomeEvento = { INSERT: "inserir", UPDATE: "atualizar", DELETE: "apagar" };
const limpaClausula = (s) => s.replace(/\\'/g, "'").replace(/_utf8mb4/g, "").replace(/`/g, "");

function extrairCreate(nome) {
  const i = SCRIPT.indexOf(`CREATE TABLE ${nome} (`);
  if (i < 0) throw new Error("CREATE TABLE não encontrado: " + nome);
  const j = SCRIPT.indexOf(") ENGINE=InnoDB;", i) + ") ENGINE=InnoDB;".length;
  return SCRIPT.slice(i, j);
}

module.exports = (c, d, L) => {
  const bd = d.bd;
  const tabelas = Object.keys(bd.tabelas);
  const nCheck = Object.values(bd.tabelas).reduce((a, t) => a + t.checks.length, 0);

  // ---- validações: nada fica por descrever
  for (const t of tabelas) {
    if (!ORDEM.includes(t) || !PROPOSITO[t]) throw new Error("Tabela sem descrição: " + t);
    for (const col of bd.tabelas[t].colunas) if (!DESC[t][col.nome]) throw new Error(`Coluna sem descrição: ${t}.${col.nome}`);
    for (const k of Object.keys(DESC[t])) if (!bd.tabelas[t].colunas.some((x) => x.nome === k)) throw new Error(`Descrição de coluna que não existe: ${t}.${k}`);
    for (const k of bd.tabelas[t].checks) if (!CHECKS[k.nome]) throw new Error("CHECK sem descrição: " + k.nome);
  }
  for (const g of bd.gatilhos) if (!GATILHOS[g.nome]) throw new Error("Gatilho sem descrição: " + g.nome);
  for (const v of bd.vistas) if (!VISTAS[v.nome]) throw new Error("Vista sem descrição: " + v.nome);
  if (bd.gatilhos.length !== Object.keys(GATILHOS).length) throw new Error("Número de gatilhos descritos diferente do da base de dados");

  // ---- dicionário de dados
  const chaveTexto = (tab, col) => {
    const ks = tab.chaves.filter((k) => k.coluna === col);
    const partes = [];
    if (ks.some((k) => k.tipo === "PRIMARY KEY")) partes.push("PK");
    for (const k of ks) if (k.tipo === "FOREIGN KEY") partes.push(`FK → ${k.ref_tabela}`);
    for (const k of ks.filter((x) => x.tipo === "UNIQUE")) partes.push(tab.chaves.filter((x) => x.nome === k.nome && x.tipo === "UNIQUE").length > 1 ? "UQ*" : "UQ");
    return partes.join(", ");
  };

  const blocoTabela = (nome) => {
    const t = bd.tabelas[nome];
    const linhas = t.colunas.map((col) => [
      `\`${col.nome}\``, tipoBonito(col.tipo), { t: col.nulo ? "sim" : "não", alinhar: "centro" }, chaveTexto(t, col.nome), DESC[nome][col.nome],
    ]);
    const fks = [...new Map(t.chaves.filter((k) => k.tipo === "FOREIGN KEY").map((k) => [k.nome, k])).values()];
    const compostos = [...new Set(t.chaves.filter((k) => k.tipo === "UNIQUE").map((k) => k.nome))]
      .map((n) => t.chaves.filter((k) => k.nome === n).map((k) => k.coluna)).filter((cols) => cols.length > 1);
    const idx = t.indices.filter((i) => i.nome.startsWith("idx_"));
    const notas = [];
    if (fks.length) notas.push(`**Chaves estrangeiras:** ${fks.map((k) => `\`${k.coluna}\` → \`${k.ref_tabela}\``).join("; ")}.`);
    if (compostos.length) notas.push(`**Único em conjunto** (as colunas marcadas UQ* na coluna «Chave»): ${compostos.map((cols) => cols.map((x) => `\`${x}\``).join(" e ")).join("; ")}.`);
    if (t.checks.length) notas.push(`**Restrições CHECK:** ${t.checks.map((k) => `\`${k.nome}\``).join(", ")} (secção {sec:bd-checks}).`);
    if (idx.length) notas.push(`**Índices de apoio:** ${idx.map((i) => `\`${i.nome}\` (${i.colunas.map((x) => `\`${x}\``).join(", ")})`).join("; ")}.`);
    return [
      c.h3(nome),
      c.p(PROPOSITO[nome], { manter: true, depois: 80 }),
      ...c.tabela({
        cab: ["Coluna", "Tipo", "Nulo", "Chave", "Descrição"], larg: [1750, 1350, 520, 1250, 4540], fonte: 17, alinhar: [null, null, "centro"], juntar: false, zebra: true, linhas,
      }),
      ...notas.map((n, i) => c.p(n, { tam: 19, depois: i === notas.length - 1 ? 160 : 40 })),
    ];
  };

  // ---- consultas com os resultados reais
  const tabelaResultado = (res) => {
    // Resultados com muitas colunas: as que têm o mesmo valor em todas as linhas indicam-se uma só vez, para a tabela caber na página.
    let colunas = res.colunas.map((_, j) => j);
    const fixas = [];
    if (res.colunas.length >= 9 && res.linhas.length > 1) {
      for (const j of colunas) if (res.linhas.every((l) => l[j] !== null && l[j] === res.linhas[0][j])) fixas.push(j);
      if (fixas.length >= 3) colunas = colunas.filter((j) => !fixas.includes(j)); else fixas.length = 0;
    }
    const nCol = colunas.length;
    const cab = colunas.map((j) => res.colunas[j]);
    const linhas = res.linhas.map((l) => colunas.map((j) => l[j]));
    const comp = cab.map((h, j) => Math.max(h.length, ...linhas.map((l) => String(l[j] === null ? "—" : l[j]).length), 4));
    const fonte = nCol >= 9 ? 14 : nCol >= 6 ? 15 : 16;
    const nota = fixas.length
      ? [c.p(`Para a tabela caber na página, as ${fixas.length} colunas com o mesmo valor em todas as linhas indicam-se só aqui: ${fixas.map((j) => `\`${res.colunas[j]}\` = ${res.linhas[0][j]}`).join("; ")}.`, { tam: 19, cor: L.SUAVE, manter: true, depois: 60 })]
      : [];
    return [...nota, ...c.tabela({
      cab: cab.map((h) => `\`${h}\``), larg: comp.map((x) => Math.min(x, 26) + 2), fonte, cabFonte: fonte,
      linhas: linhas.map((l) => l.map((v) => (v === null ? { t: "NULL", cor: L.SUAVE } : v))),
      alinhar: cab.map((_, j) => (linhas.every((l) => l[j] === null || /^-?[\d.,]+$/.test(l[j])) ? "direita" : null)),
      juntar: true,
    })];
  };

  const consultas = () => d.sql.consultas.flatMap((q) => {
    const r = EXEC.consultas.find((x) => x.id === q.id);
    const nota = r.n_linhas > r.linhas.length ? ` Mostram-se as primeiras ${r.linhas.length} de ${r.n_linhas} linhas.` : ` ${r.n_linhas} ${r.n_linhas === 1 ? "linha" : "linhas"}.`;
    return [
      c.h3(`${q.id} (${q.uc}): ${q.titulo}`),
      c.p(NOTAS_CONSULTAS[q.id], { manter: true, depois: 60 }),
      ...c.codigo(q.sql, { tam: 16, manter: 3 }),
      c.p(`Resultado com os dados de exemplo.${nota}`, { tam: 19, cor: L.SUAVE, manter: true, depois: 60 }),
      ...tabelaResultado(r),
    ];
  });

  // ---- privilégios
  const priv = ["SELECT", "INSERT", "UPDATE", "DELETE"];
  const grants = d.sql.grants.map((g) => [
    `\`${g.tabela}\``, ...priv.map((p) => ({ t: g.privilegios.includes(p) ? "sim" : "", alinhar: "centro", fundo: g.privilegios.includes(p) ? L.AZUL_CLARO : undefined })),
  ]);

  // ---- dados de exemplo
  const ex = EXEC.exemplo;
  const pequena = (res, larg, extra = {}) => c.tabela({ cab: res.colunas, larg, linhas: res.linhas.map((l) => l.map((v) => (v === null ? { t: "—", cor: L.SUAVE } : v))), fonte: 17, ...extra });

  return [
    c.h1("Base de dados", { id: "bd" }),
    c.p(`O modelo de dados está implementado para MySQL 8.0.16 ou superior (a primeira versão que aplica as restrições CHECK), no ficheiro \`db/gesrec_schema.sql\`, pronto a abrir no MySQL Workbench. O ficheiro apaga e volta a criar a base de dados \`gesrec\` e tem, por esta ordem: as ${tabelas.length} tabelas (com o motor InnoDB e a codificação utf8mb4), os gatilhos que aplicam as regras de negócio, três vistas, os dados de exemplo, a conta da aplicação, ${d.sql.consultas.length} consultas de demonstração e ${d.sql.testes.length} testes às regras. O enunciado pede pelo menos 6 a 8 tabelas e uma ligação N:N; o modelo tem ${tabelas.length} tabelas e 2 ligações N:N.`),
    c.p("Em números:", { manter: true, depois: 60 }),
    ...c.pontos([
      `${tabelas.length} tabelas: ${tabelas.length - 2} entidades e 2 tabelas de ligação (as das relações N:N, a verde no diagrama).`,
      `${nCheck} restrições CHECK, além das chaves primárias, únicas e estrangeiras.`,
      `${bd.gatilhos.length} gatilhos, que impõem as regras que dependem de outras tabelas ou do estado anterior.`,
      `${bd.vistas.length} vistas e uma conta própria da aplicação, com privilégios mínimos.`,
      `${d.sql.linhas_script} linhas de SQL, com dados de exemplo que seguem o ciclo de vida real e por isso passam por todos os gatilhos.`,
    ]),

    // ------------------------------------------------------------------ ER
    c.h2("Modelo entidade-relação", { id: "bd-er" }),
    c.p("O diagrama entidade-relação foi desenhado a partir das tabelas do próprio script, por isso não pode desencontrar-se dele. Usa a notação de pé de galinha: a barra dupla indica «um» e o círculo com o pé indica «zero ou mais»; uma chave estrangeira a itálico (como `id_aprovador`) é opcional. Os nomes das ligações são os das colunas das chaves estrangeiras. A {fig:er} está numa página própria, em formato horizontal."),
    c.paisagem(() => [
      ...c.figura("docs/diagramas/saida/er.png", {
        id: "er", legenda: "Diagrama entidade-relação da base de dados gesrec. As tabelas a verde são as duas tabelas de ligação das relações N:N.", alturaPx: 590,
        alt: "Diagrama entidade-relação com as nove tabelas da base de dados gesrec e as suas ligações",
      }),
    ]),

    // ------------------------------------------------------------------ dicionário
    c.h2("Tabelas e dicionário de dados", { id: "dicionario" }),
    c.p("Cada tabela tem uma chave primária gerada pela base de dados (exceto a de ligação `versao_parametro`, que tem chave composta). Todas as chaves estrangeiras usam `NO ACTION` ao apagar e ao atualizar: nada se apaga em cascata, e o que tem histórico desativa-se em vez de se apagar (RN16). Os tipos e as chaves das tabelas seguintes são lidos da própria base de dados e as descrições seguem as regras de negócio do capítulo {sec:req}."),
    ...ORDEM.flatMap(blocoTabela),

    // ------------------------------------------------------------------ N:N
    c.h2("As duas ligações N:N", { id: "bd-nn" }),
    c.p("Uma ligação N:N não existe diretamente no modelo relacional. Resolve-se com uma tabela de ligação, que referencia as duas tabelas e guarda os dados da própria ligação. O modelo tem duas, e as duas aparecem no diagrama de classes como classes de associação."),
    c.p("**`versao_parametro`: versões e parâmetros.** Uma versão usa vários parâmetros e um parâmetro entra em várias versões. A chave primária é composta por `id_versao` e `id_parametro`, e é ela que impede o mesmo parâmetro duas vezes na mesma versão (RN08). A ligação tem dados próprios: o valor nominal, o mínimo e o máximo.", { manter: true }),
    ...c.codigo(extrairCreate("versao_parametro"), { tam: 16, manter: 4 }),
    c.p("**`atribuicao`: máquinas e versões.** Uma máquina usa várias versões ao longo do tempo e uma versão está atribuída a várias máquinas. Esta tabela tem chave própria (`id_atribuicao`) e não composta, por duas razões: a mesma máquina e a mesma versão podem ter vários períodos de atribuição (atribui-se, termina-se e volta a atribuir-se) e os lotes ligam-se à atribuição, não à máquina nem à versão soltas. A ligação tem dados próprios: quem atribuiu e o período.", { manter: true }),
    ...c.codigo(extrairCreate("atribuicao"), { tam: 16, manter: 4 }),
    c.p("A consulta Q2 (secção {sec:bd-consultas}) atravessa as duas ligações de uma vez: da máquina à atribuição em vigor, da atribuição à versão e da versão aos seus parâmetros. A versão anterior deste trabalho tinha uma terceira ligação N:N, entre execuções e parâmetros, para guardar os valores efetivos de cada lote; saiu com a simplificação do modelo."),

    // ------------------------------------------------------------------ CHECK
    c.h2("Restrições CHECK", { id: "bd-checks" }),
    c.p(`As restrições declarativas tratam do que se vê numa só linha. O MySQL aplica-as desde a versão 8.0.16 e recusa a gravação com a mensagem «Check constraint ... is violated». Os nomes que começam por \`ck_rn\` dizem a regra de negócio que impõem.`, { manter: true }),
    ...c.tabela({
      id: "tab-checks", legenda: `As ${nCheck} restrições CHECK.`,
      cab: ["Restrição", "Tabela", "O que garante", "Regra"], larg: [2900, 1500, 4300, 700], fonte: 17, alinhar: [null, null, null, "centro"],
      linhas: Object.entries(bd.tabelas).flatMap(([t, v]) => v.checks.map((k) => [`\`${k.nome}\``, `\`${t}\``, CHECKS[k.nome][0], CHECKS[k.nome][1]])),
    }),

    // ------------------------------------------------------------------ gatilhos
    c.h2("Gatilhos", { id: "bd-gatilhos" }),
    c.p(`O que depende de outras tabelas ou do estado anterior não cabe numa restrição e é tratado por ${bd.gatilhos.length} gatilhos. Cada um recusa a operação com um erro (\`SIGNAL SQLSTATE '45000'\`) cuja mensagem começa pelo código da regra, por exemplo «RN04: ...». A aplicação mostra essa mensagem ao utilizador. Nos nomes, \`bi\` quer dizer antes de inserir (before insert), \`bu\` antes de atualizar (before update), \`bd\` antes de apagar (before delete) e \`au\` depois de atualizar (after update).`, { manter: true }),
    ...c.tabela({
      id: "tab-gatilhos", legenda: "Gatilhos e as regras que aplicam.",
      cab: ["Gatilho", "Quando", "Regras", "O que faz"], larg: [2450, 1700, 1000, 4250], fonte: 17,
      linhas: bd.gatilhos.map((g) => [`\`${g.nome}\``, `${nomeMomento[g.momento]} ${nomeEvento[g.evento]} em \`${g.tabela}\``, GATILHOS[g.nome][0], GATILHOS[g.nome][1]]),
    }),
    c.p("Duas regras não precisam de gatilho: a RN14 (lote único) fica a cargo da restrição `UNIQUE` de `execucao.codigo_lote`, e a RN16 (desativar em vez de apagar) depende das colunas `ativo` e `estado` e dos privilégios da conta da aplicação, que não pode apagar dados com histórico."),
    c.p("Não há procedimentos armazenados. A criação de uma versão a partir de outra faz-se na aplicação, numa só transação (RNF06), e o número da versão é dado pelo gatilho `trg_versao_receita_bi`."),

    // ------------------------------------------------------------------ vistas
    c.h2("Vistas", { id: "bd-vistas" }),
    c.p("As vistas escondem junções que se repetem e dão nomes legíveis às colunas. A aplicação usa-as nos ecrãs do Operador e na rastreabilidade.", { manter: true }),
    ...c.tabela({
      id: "tab-vistas", legenda: "Vistas da base de dados.",
      cab: ["Vista", "O que mostra", "Onde se usa"], larg: [2500, 4600, 2300], fonte: 18,
      linhas: bd.vistas.map((v) => [`\`${v.nome}\``, VISTAS[v.nome][0], VISTAS[v.nome][1]]),
    }),

    // ------------------------------------------------------------------ privilégios
    c.h2("Conta da aplicação e privilégios", { id: "grants" }),
    c.p("A aplicação não se liga à base de dados como administrador. Liga-se com a conta `gesrec_app`, criada no fim do script com os privilégios mínimos (RS09): não pode criar, alterar nem apagar tabelas, e só pode apagar linhas de `versao_parametro`, que é o que acontece quando o Técnico retira um parâmetro de um rascunho (e mesmo isso passa pelo gatilho `trg_versao_parametro_bd`). Na auditoria só pode ler e inserir. A palavra-passe da conta, no script, é só para demonstração e deve ser trocada numa instalação real."),
    ...c.tabela({
      id: "tab-grants", legenda: "Privilégios da conta gesrec_app.",
      cab: ["Tabela ou vista", "SELECT", "INSERT", "UPDATE", "DELETE"], larg: [3400, 1500, 1500, 1500, 1500], fonte: 18, linhas: grants, juntar: true,
    }),
    c.p("Há um teste (`test_conta_da_aplicacao_tem_privilegios_minimos`) que lê os privilégios da conta e confirma que correspondem a esta tabela."),

    // ------------------------------------------------------------------ dados de exemplo
    c.h2("Dados de exemplo", { id: "bd-exemplo" }),
    c.p("Os dados de exemplo seguem o ciclo de vida real (rascunho, revisão, decisão, atribuição, lote), por isso passam por todos os gatilhos ao serem carregados. Servem para demonstrar a aplicação e as consultas. As contas de utilizador têm todas a mesma palavra-passe de demonstração (ver o anexo {sec:anexo-instalar}).", { manter: true }),
    ...c.tabela({
      id: "tab-contagens", legenda: "Linhas de cada tabela nos dados de exemplo.",
      cab: ["Tabela", "Linhas", "Tabela", "Linhas", "Tabela", "Linhas"], larg: [2000, 900, 2000, 900, 2000, 900], fonte: 18, alinhar: [null, "direita", null, "direita", null, "direita"],
      linhas: [0, 1, 2].map((i) => [0, 1, 2].flatMap((j) => { const t = ORDEM[i + 3 * j]; return [`\`${t}\``, String(bd.contagens_exemplo[t])]; })),
    }),
    c.p("Utilizadores, um por perfil e um perfil com dois:", { manter: true, depois: 40 }),
    ...pequena(ex.utilizadores, [3400, 2600, 3400]),
    c.p("Máquinas. A `EXT-01` está em manutenção e a `INJ-05` está ativa mas sem receita, para se verem os dois casos:", { manter: true, depois: 40 }),
    ...pequena(ex.maquinas, [2000, 4400, 3000]),
    c.p("Versões, que cobrem os cinco estados:", { manter: true, depois: 40 }),
    ...pequena(ex.versoes, [1500, 1000, 2000, 2450, 2450]),
    c.p("Lotes, com um em curso, para se experimentar o ecrã do Operador:", { manter: true, depois: 40 }),
    ...pequena(ex.lotes, [1900, 1500, 1500, 1000, 2000, 1500]),

    // ------------------------------------------------------------------ consultas
    c.h2("Consultas de demonstração", { id: "bd-consultas" }),
    c.p(`O script traz ${d.sql.consultas.length} consultas que mostram os casos de uso a funcionar sobre os dados de exemplo. Os resultados abaixo foram obtidos ao correr cada consulta numa base de dados criada de novo a partir do script (em ${EXEC.executado_em}). Como as vistas de vigência usam o momento atual, a Q1, a Q2 e a Q7 dependem do dia em que se correm.`),
    ...consultas(),

    // ------------------------------------------------------------------ testes SQL
    c.h2("Testes às regras de negócio", { id: "testes-sql" }),
    c.p(`O script traz ${d.sql.testes.length} testes às regras, em comentário: tira-se o comentário a uma instrução de cada vez e cada uma tem de falhar com a mensagem da regra. A coluna «Mensagem obtida» foi lida ao executar cada instrução numa base de dados criada a partir do script, e é igual à esperada nos ${d.sql.testes.length} casos. Estes e outros casos estão automatizados em \`tests/test_bd_regras.py\` (secção {sec:testes-bd}).`, { manter: true }),
    ...c.tabela({
      id: "tab-testes-sql", legenda: "Testes SQL às regras de negócio.",
      cab: ["Teste", "Regra", "O que se tenta", "Instrução", "Mensagem obtida"], larg: [550, 650, 2000, 3300, 2900], fonte: 16, alinhar: ["centro", "centro"],
      linhas: d.sql.testes.map((t) => [t.id, t.rn, t.titulo, `\`${t.sql}\``, EXEC.testes.find((x) => x.id === t.id).mensagem]),
    }),

    // ------------------------------------------------------------------ Workbench
    c.h2("Como abrir no MySQL Workbench", { id: "bd-workbench" }),
    ...c.numerada([
      "Abrir o MySQL Workbench e ligar ao servidor local (MySQL 8.0.16 ou superior) com uma conta que possa criar bases de dados e contas, por exemplo `root`.",
      "Em **File > Open SQL Script**, escolher `db/gesrec_schema.sql`.",
      "Executar o script inteiro (o ícone do raio, ou **Ctrl+Shift+Enter**). O script apaga e volta a criar a base de dados `gesrec`.",
      "No painel **SCHEMAS**, atualizar a lista e abrir `gesrec`: aparecem as 9 tabelas, as 3 vistas e os 12 gatilhos.",
      "Para ver o diagrama no próprio Workbench, usar **Database > Reverse Engineer**, escolher a ligação e o esquema `gesrec` e seguir até ao fim.",
      "Para correr as consultas Q1 a Q8, copiar cada uma do fim do script e executá-la. Para os testes T1 a T8, tirar o comentário a uma instrução de cada vez: no Workbench um erro interrompe o resto do script, por isso correm-se uma a uma.",
    ]),
    c.p("Sem o Workbench, o mesmo script carrega-se com `python db/carregar_bd.py` (recria `gesrec`) ou com `mysql -u root -p < db/gesrec_schema.sql`."),
  ];
};
