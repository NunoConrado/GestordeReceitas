// Os 15 casos de uso do GesRec, descritos como a aplicação os cumpre.
const PERFIS = {
  OP: "Operador", TEC: "Técnico de Processo", APR: "Aprovador (Qualidade)", ADM: "Administrador",
};

const UC = [
  { id: "UC01", nome: "Autenticar e gerir a própria conta", atores: ["Operador", "Técnico de Processo", "Aprovador (Qualidade)", "Administrador"],
    objetivo: "Entrar na aplicação, sair dela e alterar a própria palavra-passe.",
    pre: ["O utilizador tem uma conta ativa."],
    fluxo: [
      "O utilizador abre a página de entrada e escreve o nome de utilizador e a palavra-passe.",
      "O sistema verifica as credenciais, inicia a sessão e regista o acesso na auditoria.",
      "O sistema mostra o início do perfil, com o menu que esse perfil pode usar.",
      "Para mudar a palavra-passe, o utilizador abre «A minha conta», indica a palavra-passe atual e a nova, e o sistema guarda o novo resumo e regista a alteração.",
      "Ao carregar em «Sair», a sessão termina.",
    ],
    alt: [
      "Credenciais erradas: a mensagem é a mesma para qualquer causa (utilizador inexistente ou palavra-passe errada) e a falha fica na auditoria.",
      "Cinco falhas seguidas: a conta fica bloqueada durante 15 minutos (RS03).",
      "Conta desativada: a entrada é recusada.",
      "Sessão parada há mais de 30 minutos: o utilizador tem de entrar de novo (RS06).",
      "Palavra-passe nova com menos de 10 caracteres ou sem letras e números: é recusada.",
    ],
    pos: "Há uma sessão ativa, ligada ao perfil do utilizador, ou nenhuma.", rf: "RF01, RF03, RF04", rn: "—", ecras: "Wireframe 01; captura 01" },

  { id: "UC02", nome: "Gerir utilizadores", atores: ["Administrador"],
    objetivo: "Criar, editar, ativar e desativar utilizadores e dar-lhes um perfil.",
    pre: ["O Administrador tem sessão iniciada."],
    fluxo: [
      "O Administrador abre «Utilizadores» e vê a lista, que pode pesquisar e filtrar por perfil.",
      "Escolhe «Novo utilizador» ou «Editar».",
      "Preenche o nome completo, o nome de utilizador (só na criação), o e-mail e o perfil; na criação indica a palavra-passe inicial; na edição pode ativar ou desativar a conta e definir uma nova palavra-passe.",
      "O sistema valida os dados, grava e regista na auditoria; as mudanças de perfil ficam registadas.",
    ],
    alt: [
      "Nome de utilizador ou e-mail repetidos: o sistema recusa e diz qual é o campo.",
      "O Administrador não se pode desativar nem mudar o próprio perfil.",
      "Os utilizadores não se apagam: desativam-se, para manter o histórico (RN16).",
    ],
    pos: "O utilizador fica criado ou atualizado e a ação fica na auditoria.", rf: "RF02, RF04", rn: "RN16", ecras: "Wireframes 13 e 14; captura 24" },

  { id: "UC03", nome: "Gerir máquinas", atores: ["Técnico de Processo", "Administrador"],
    objetivo: "Manter as máquinas a que se atribuem receitas.",
    pre: ["O utilizador tem sessão iniciada com um destes perfis."],
    fluxo: [
      "O utilizador abre «Máquinas» e vê a lista com o estado de cada uma.",
      "Escolhe «Nova máquina» ou «Editar» e preenche o código (único), a designação, o tipo, a localização e o estado (Ativa, Em manutenção ou Inativa).",
      "O sistema valida, grava e regista na auditoria; a mudança de estado fica com o estado anterior e o novo.",
    ],
    alt: [
      "Código repetido ou com caracteres inválidos: é recusado.",
      "Uma máquina em manutenção ou inativa não recebe atribuições nem lotes (RN09, RN12).",
      "As máquinas não se apagam.",
    ],
    pos: "A máquina fica registada ou atualizada.", rf: "RF05", rn: "RN09, RN12, RN16", ecras: "Captura 25" },

  { id: "UC04", nome: "Gerir parâmetros", atores: ["Técnico de Processo"],
    objetivo: "Manter o catálogo de parâmetros de processo (temperaturas, pressões, tempos, etc.).",
    pre: ["O Técnico de Processo tem sessão iniciada."],
    fluxo: [
      "O técnico abre «Parâmetros» e vê o catálogo, ordenado pelo nome.",
      "Escolhe «Novo parâmetro» ou «Editar» e preenche o nome (único), a unidade e, se quiser, os limites absolutos mínimo e máximo.",
      "O sistema valida (o mínimo não pode ser maior do que o máximo), grava e regista na auditoria.",
    ],
    alt: [
      "Nome repetido: é recusado.",
      "Um parâmetro desativado deixa de poder entrar em versões novas, mas continua nas versões em que já estava (RN16).",
    ],
    pos: "O parâmetro fica disponível (ou indisponível) para os editores de versões.", rf: "RF06", rn: "RN07, RN16", ecras: "Captura 10" },

  { id: "UC05", nome: "Gerir receitas", atores: ["Técnico de Processo", "Aprovador (Qualidade)"],
    objetivo: "Criar e desativar receitas e consultar o seu histórico de versões.",
    pre: ["O utilizador tem sessão iniciada. Só o Técnico de Processo cria e desativa; o Aprovador só consulta."],
    fluxo: [
      "O utilizador abre «Receitas» e vê a lista, com pesquisa por código, nome e produto e o filtro «Com versão» por estado.",
      "Para criar, o técnico escolhe «Nova receita» e indica o código (único), o nome, o produto e a descrição.",
      "O sistema cria a receita com a versão 1 em rascunho e abre o editor (UC06).",
      "Ao abrir uma receita, o utilizador vê o histórico: cada versão com o estado, o número de parâmetros, quem a criou e quando, e quem decidiu e quando.",
    ],
    alt: [
      "Código repetido: é recusado.",
      "Uma receita com atribuições em aberto não se desativa, e uma receita desativada não aceita versões novas.",
    ],
    pos: "A receita fica registada, com o histórico das suas versões.", rf: "RF07, RF25", rn: "RN03, RN16", ecras: "Wireframe 03; capturas 03 e 04" },

  { id: "UC06", nome: "Criar e editar versão", atores: ["Técnico de Processo"],
    objetivo: "Definir os parâmetros de uma versão de receita, com nominal, mínimo e máximo.",
    pre: ["Existe uma receita ativa. Só se editam versões em rascunho (RN02)."],
    fluxo: [
      "Na página da receita, no painel «Criar versão nova», o técnico escolhe em «Partir de» uma versão vazia ou a cópia dos valores de uma versão existente, e carrega em «Criar rascunho».",
      "O sistema cria a versão em rascunho com o número seguinte (RN03). Os parâmetros desativados não se copiam e o técnico é avisado.",
      "No editor, o técnico acrescenta ou retira parâmetros do catálogo e escreve o valor nominal, o mínimo e o máximo (aceita vírgula decimal).",
      "O editor assinala logo os valores inválidos, junto ao campo.",
      "Ao guardar, o sistema valida todas as linhas e grava-as numa só transação.",
    ],
    alt: [
      "Mínimo ≤ nominal ≤ máximo não cumprido, ou valores fora dos limites absolutos: o erro aparece junto ao campo e nada se grava (RN07).",
      "O mesmo parâmetro duas vezes: é recusado (RN08).",
      "Versão que já não é rascunho: só se pode ler.",
      "Carregar em Enter no editor guarda; não retira linhas.",
    ],
    pos: "A versão fica em rascunho com os parâmetros gravados.", rf: "RF08, RF09, RF10, RF11", rn: "RN02, RN03, RN07, RN08, RN16", ecras: "Wireframe 05; capturas 06 e 07" },

  { id: "UC07", nome: "Submeter versão para aprovação", atores: ["Técnico de Processo"],
    objetivo: "Entregar um rascunho ao Aprovador.", ext: "estende UC06",
    pre: ["A versão está em rascunho e tem pelo menos um parâmetro."],
    fluxo: [
      "O técnico escolhe «Submeter para aprovação» e confirma na caixa que aparece.",
      "O sistema passa a versão a «Em revisão», regista a data de submissão e a auditoria.",
      "A versão deixa de se poder editar e aparece na fila do Aprovador.",
    ],
    alt: ["Versão sem parâmetros: o sistema recusa (RN06)."],
    pos: "A versão está em revisão.", rf: "RF12", rn: "RN01, RN02, RN06", ecras: "Wireframes 04 e 05" },

  { id: "UC08", nome: "Aprovar ou rejeitar versão", atores: ["Aprovador (Qualidade)"],
    objetivo: "Decidir sobre as versões que esperam aprovação.",
    pre: ["Há versões em revisão. O Aprovador não criou a versão que vai decidir."],
    fluxo: [
      "O Aprovador abre «Aprovações» e vê as versões em revisão, da mais antiga para a mais recente.",
      "Escolhe «Analisar» e vê a ficha: parâmetros, notas e, se quiser, a comparação com outra versão (UC13).",
      "Escolhe «Aprovar» ou «Rejeitar»; para rejeitar escreve o comentário.",
      "O sistema pede confirmação, grava o aprovador, a data e o comentário e regista na auditoria.",
    ],
    alt: [
      "Quem criou a versão vê um aviso em vez do formulário: não decide as suas próprias versões (RN04).",
      "Uma rejeição sem comentário é recusada (RN05).",
      "A decisão só se toma uma vez; uma segunda tentativa é recusada (RN01).",
    ],
    pos: "A versão fica Aprovada ou Rejeitada.", rf: "RF13, RF14, RF16", rn: "RN01, RN04, RN05", ecras: "Wireframes 04 e 07; capturas 14, 15 e 16" },

  { id: "UC09", nome: "Tornar obsoleta uma versão", atores: ["Técnico de Processo", "Aprovador (Qualidade)"],
    objetivo: "Retirar de uso uma versão aprovada.",
    pre: ["A versão está aprovada."],
    fluxo: [
      "O utilizador abre a ficha da versão e, no painel «Retirar de uso», escreve o motivo.",
      "Escolhe «Tornar obsoleta» e confirma na caixa que aparece.",
      "O sistema passa a versão a «Obsoleta», termina as atribuições em aberto dessa versão (RN11) e regista na auditoria.",
    ],
    alt: [
      "Sem motivo: é recusado (RN05).",
      "Se houver um lote em curso numa dessas atribuições, a aplicação recusa até o lote terminar.",
    ],
    pos: "A versão fica obsoleta e deixa de estar em uso nas máquinas.", rf: "RF15", rn: "RN05, RN11", ecras: "Wireframe 04; captura 05" },

  { id: "UC10", nome: "Atribuir e revogar versão a máquina", atores: ["Técnico de Processo"],
    objetivo: "Dizer que versão de cada receita está em uso em cada máquina.",
    pre: ["Existe uma versão aprovada e uma máquina ativa."],
    fluxo: [
      "O técnico abre «Atribuições» e escolhe «Atribuir uma receita».",
      "Escolhe a máquina, a versão aprovada e a data de início (por omissão, agora).",
      "O sistema valida as regras RN09 e RN10, grava a atribuição e regista na auditoria.",
      "Para revogar uma atribuição, o técnico escolhe «Terminar» na linha respetiva e confirma; o sistema define a data de fim.",
      "Na ficha de uma versão aprovada, «Enviar às máquinas (simulado)» mostra o que se enviaria às máquinas com a receita atribuída (RI13).",
    ],
    alt: [
      "Versão não aprovada ou máquina que não está ativa: é recusado (RN09).",
      "A máquina já tem uma atribuição em aberto da mesma receita: é recusado (RN10); para mudar de versão revoga-se primeiro a anterior.",
      "Uma atribuição com data de início futura só passa a vigorar nessa data.",
      "Não se termina uma atribuição com lote em curso.",
    ],
    pos: "A máquina fica com a versão atribuída, ou sem ela.", rf: "RF18, RF19", rn: "RN09, RN10, RN11", ecras: "Wireframe 08; capturas 11 e 12" },

  { id: "UC11", nome: "Consultar a receita vigente da máquina", atores: ["Operador"],
    objetivo: "Ver, na máquina, a receita que pode usar e os seus parâmetros.",
    pre: ["O Operador tem sessão iniciada."],
    fluxo: [
      "O Operador vê no início as máquinas, cada uma com a receita vigente e o lote em curso, se houver.",
      "Escolhe a máquina.",
      "O sistema mostra a receita: código, versão, quem a aprovou e quando, e a tabela de parâmetros com o valor nominal, o mínimo e o máximo, em letra grande.",
    ],
    alt: [
      "Máquina sem receita vigente: o ecrã diz «Sem receita vigente» e não oferece o início de lotes.",
      "Máquina em manutenção ou inativa: aparece assinalada e não permite iniciar lotes.",
    ],
    pos: "O Operador sabe com que valores deve trabalhar.", rf: "RF20", rn: "RN09", ecras: "Wireframes 09 e 10; capturas 19, 20 e 21" },

  { id: "UC12", nome: "Executar um lote", atores: ["Operador"], ext: "inclui UC11",
    objetivo: "Registar a produção de um lote com a receita vigente.",
    pre: ["A máquina tem uma atribuição vigente e nenhum lote em curso."],
    fluxo: [
      "Na página da máquina, o Operador escreve ou lê com o leitor de código de barras o código do lote (o sistema sugere o seguinte) e escolhe «Iniciar lote».",
      "O sistema cria o lote em curso, ligado à atribuição, e regista na auditoria.",
      "No fim, o Operador escolhe «Concluir lote», indica a quantidade produzida e confirma; ou «Interromper», indicando o motivo.",
      "O sistema passa o lote a Concluído ou Interrompido, com a data de fim, e já não o deixa alterar.",
    ],
    alt: [
      "Código de lote repetido: é recusado (RN14).",
      "Máquina com lote em curso, sem atribuição vigente ou fora de serviço: é recusado (RN12).",
      "Quantidade que não seja um inteiro positivo, ou interrupção sem motivo: é recusado (RN13).",
      "Outro Operador pode terminar o lote (troca de turno); a auditoria diz quem o fez.",
    ],
    pos: "O lote fica registado com a versão da receita usada.", rf: "RF21, RF22, RF23", rn: "RN12, RN13, RN14", ecras: "Wireframe 10; capturas 20 e 21" },

  { id: "UC13", nome: "Comparar versões", atores: ["Técnico de Processo", "Aprovador (Qualidade)"], ext: "estende UC08",
    objetivo: "Ver o que mudou entre duas versões da mesma receita.",
    pre: ["A receita tem pelo menos duas versões."],
    fluxo: [
      "A partir da ficha de uma versão, o utilizador escolhe, em «Comparar», a outra versão e carrega em «Ver diferenças».",
      "O sistema mostra as duas lado a lado, com os parâmetros acrescentados, retirados e alterados realçados em texto e em cor.",
    ],
    alt: ["Versões de receitas diferentes: a comparação é recusada."],
    pos: "O utilizador percebe as diferenças antes de decidir ou de atribuir.", rf: "RF17", rn: "—", ecras: "Wireframe 06; captura 08" },

  { id: "UC14", nome: "Consultar auditoria e rastreabilidade", atores: ["Aprovador (Qualidade)", "Administrador", "Técnico de Processo"],
    objetivo: "Saber quem fez o quê e com que receita se produziu cada lote.",
    pre: ["O Aprovador e o Administrador consultam a auditoria e os lotes; o Técnico de Processo só consulta os lotes."],
    fluxo: [
      "Na «Auditoria», o utilizador filtra por utilizador, por «Sobre» (a entidade), por ação e por período, e percorre as páginas de 20 registos.",
      "Em «Lotes», pesquisa por código e filtra por estado, máquina e período.",
      "Ao abrir um lote, o sistema mostra a máquina, a receita e a versão usadas, quem a aprovou e quando, o operador, a quantidade e os parâmetros em vigor.",
    ],
    alt: ["Datas inválidas nos filtros: o sistema avisa e ignora o filtro.", "Lote inexistente: página de erro «Não encontrado»."],
    pos: "—", rf: "RF23, RF24, RF25, RF26, RF27", rn: "RN15", ecras: "Wireframes 11 e 12; capturas 17, 18 e 23" },

  { id: "UC15", nome: "Exportar em CSV e PDF", atores: ["Técnico de Processo", "Aprovador (Qualidade)", "Administrador"], ext: "estende UC14",
    objetivo: "Levar os dados para fora da aplicação, para folhas de cálculo ou para papel.",
    pre: ["O utilizador pode ver os dados que quer exportar."],
    fluxo: [
      "Na ficha de uma versão, o utilizador escolhe «Exportar CSV» (parâmetros) ou «Ficha em PDF».",
      "Na lista de lotes, «Exportar CSV» leva os filtros ativos; na ficha de um lote, escolhe «Relatório em PDF».",
      "Na auditoria, «Exportar CSV» também leva os filtros ativos.",
    ],
    alt: ["O CSV usa ponto e vírgula, vírgula decimal e codificação UTF-8 com marca de ordem, e não executa fórmulas no Excel (RS15)."],
    pos: "O ficheiro é descarregado ou aberto.", rf: "RF28, RF29", rn: "—", ecras: "Wireframes 04, 11 e 12" },
];

// Perfis por caso de uso: X = pode usar; C = só consulta
const MATRIZ = {
  UC01: ["X", "X", "X", "X"], UC02: ["", "", "", "X"], UC03: ["", "X", "", "X"], UC04: ["", "X", "", ""], UC05: ["", "X", "C", ""],
  UC06: ["", "X", "", ""], UC07: ["", "X", "", ""], UC08: ["", "", "X", ""], UC09: ["", "X", "X", ""], UC10: ["", "X", "", ""],
  UC11: ["X", "", "", ""], UC12: ["X", "", "", ""], UC13: ["", "X", "X", ""], UC14: ["", "C", "X", "X"], UC15: ["", "X", "X", "X"],
};

module.exports = { UC, MATRIZ, PERFIS };
