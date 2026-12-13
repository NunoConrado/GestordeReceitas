// Catálogo de requisitos do GesRec, com os testes que verificam cada um.
// Os nomes dos testes são validados contra dados/testes.json: se um teste deixar de existir, o relatório não se gera.
const fs = require("fs");
const path = require("path");

const T = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "dados", "testes.json"), "utf8"));
const NOMES = new Map(); // nome do teste -> ficheiro
for (const [f, v] of Object.entries(T.ficheiros)) for (const fn of v.funcoes) NOMES.set(fn.nome, f);

// ---------------------------------------------------------------- requisitos funcionais
// prio: E essencial, I importante, D desejável
const RF = [
  { id: "RF01", modulo: "Acessos", prio: "E", uc: "UC01", texto: "O sistema deve autenticar os utilizadores por nome de utilizador e palavra-passe.",
    testes: ["test_login_certo_vai_para_o_painel", "test_login_errado_da_sempre_a_mesma_mensagem", "test_conta_desativada_nao_entra", "test_sair_faz_post_e_apaga_a_sessao"] },
  { id: "RF02", modulo: "Acessos", prio: "E", uc: "UC02", texto: "O Administrador deve poder criar, editar, ativar e desativar utilizadores e atribuir-lhes um perfil.",
    testes: ["test_utilizadores_validacoes", "test_administrador_nao_se_desativa_nem_muda_o_proprio_perfil"] },
  { id: "RF03", modulo: "Acessos", prio: "I", uc: "UC01", texto: "O utilizador deve poder alterar a sua própria palavra-passe.",
    testes: ["test_alterar_a_propria_palavra_passe"] },
  { id: "RF04", modulo: "Acessos", prio: "E", uc: "UC01 a UC15", texto: "O sistema deve limitar as funcionalidades de cada utilizador ao seu perfil.",
    testes: ["test_matriz_de_permissoes_get", "test_acoes_proibidas_dao_403_e_nao_gravam", "test_menu_so_mostra_o_que_o_perfil_pode_usar"] },
  { id: "RF05", modulo: "Dados mestre", prio: "E", uc: "UC03", texto: "O Técnico de Processo e o Administrador devem poder registar, editar e desativar máquinas (código, designação, tipo, localização e estado).",
    testes: ["test_maquinas_duplicadas_e_codigos_invalidos", "test_editar_estado_da_maquina_fica_na_auditoria"] },
  { id: "RF06", modulo: "Dados mestre", prio: "E", uc: "UC04", texto: "O Técnico de Processo deve poder manter o catálogo de parâmetros (nome, unidade e limites absolutos opcionais) e desativar parâmetros.",
    testes: ["test_parametros_limites_e_duplicados", "test_parametro_desativado_nao_se_oferece_no_editor", "test_rn16_parametro_desativado_nao_entra_em_versoes"] },
  { id: "RF07", modulo: "Receitas", prio: "E", uc: "UC05", texto: "O Técnico de Processo deve poder criar e desativar receitas (código único, nome, produto e descrição); quem consulta receitas deve poder listá-las e pesquisá-las por código, nome, produto e estado da versão.",
    testes: ["test_ciclo_completo_da_receita_ao_lote", "test_pesquisas_resistem_a_injecao_de_sql", "test_curingas_do_like_nao_devolvem_tudo"] },
  { id: "RF08", modulo: "Receitas", prio: "E", uc: "UC06", texto: "O Técnico de Processo deve poder definir, em cada versão, os parâmetros usados e, para cada um, o valor nominal, o mínimo e o máximo.",
    testes: ["test_editor_aceita_virgula_decimal_e_acrescenta_e_retira_linhas", "test_enter_no_editor_guarda_em_vez_de_retirar_uma_linha", "test_rn08_parametro_so_uma_vez_por_versao"] },
  { id: "RF09", modulo: "Receitas", prio: "E", uc: "UC06", texto: "O sistema deve validar que mínimo ≤ nominal ≤ máximo e que os valores respeitam os limites absolutos do parâmetro.",
    testes: ["test_editor_recusa_valores_invalidos_e_nao_grava_nada", "test_rn07_limites_absolutos_e_coerencia", "test_editor_assinala_valores_invalidos_na_hora", "test_parse_decimal_recusa_valores_invalidos"] },
  { id: "RF10", modulo: "Receitas", prio: "E", uc: "UC06", texto: "O Técnico de Processo deve poder criar uma nova versão de uma receita, numerada em sequência, copiando, se quiser, os valores de uma versão existente.",
    testes: ["test_nova_versao_copia_os_valores_e_salta_parametros_desativados", "test_rn03_numeracao_sequencial_e_identidade_fixa"] },
  { id: "RF11", modulo: "Receitas", prio: "E", uc: "UC06", texto: "Só se podem editar as versões em rascunho; as restantes não se alteram.",
    testes: ["test_rn02_nao_se_altera_parametro_de_versao_aprovada", "test_rn02_versoes_fora_do_rascunho_ficam_fixas", "test_rn02_rascunho_edita_se_normalmente"] },
  { id: "RF12", modulo: "Aprovação", prio: "E", uc: "UC07", texto: "O Técnico de Processo deve poder submeter para aprovação uma versão em rascunho que tenha pelo menos um parâmetro.",
    testes: ["test_submeter_sem_parametros_e_recusado_rn06", "test_rn06_submeter_exige_parametros"] },
  { id: "RF13", modulo: "Aprovação", prio: "E", uc: "UC08", texto: "O Aprovador deve poder aprovar ou rejeitar uma versão em revisão; a rejeição exige um comentário.",
    testes: ["test_rejeicao_exige_comentario_rn05", "test_rn05_rejeicao_exige_comentario_e_obsolescencia_exige_motivo", "test_rejeitar_versao_exige_comentario_e_confirmacao", "test_rn01_ciclo_completo_permitido", "test_rn01_transicoes_proibidas"] },
  { id: "RF14", modulo: "Aprovação", prio: "E", uc: "UC08", texto: "Quem cria uma versão não a pode aprovar nem rejeitar (segregação de funções).",
    testes: ["test_quem_criou_a_versao_nao_a_aprova_rn04", "test_rn04_criador_nao_aprova"] },
  { id: "RF15", modulo: "Aprovação", prio: "E", uc: "UC09", texto: "O Técnico de Processo ou o Aprovador devem poder tornar obsoleta uma versão aprovada, indicando o motivo.",
    testes: ["test_obsoletar_termina_atribuicoes_rn11", "test_rn05_rejeicao_exige_comentario_e_obsolescencia_exige_motivo", "test_rn11_obsoletar_termina_atribuicoes_em_aberto", "test_nao_se_obsoleta_nem_revoga_com_lote_em_curso"] },
  { id: "RF16", modulo: "Aprovação", prio: "I", uc: "UC08", texto: "O Aprovador deve ter uma fila com as versões que esperam decisão, da mais antiga para a mais recente.",
    testes: ["test_aprovados_pendentes_aparecem_na_fila_do_aprovador"] },
  { id: "RF17", modulo: "Receitas", prio: "I", uc: "UC13", texto: "O utilizador deve poder comparar duas versões da mesma receita, com as diferenças destacadas.",
    testes: ["test_comparar_versoes", "test_comparar_versoes_de_receitas_diferentes_e_recusado", "test_q4_diferencas_entre_versoes"] },
  { id: "RF18", modulo: "Atribuição", prio: "E", uc: "UC10", texto: "O Técnico de Processo deve poder atribuir uma versão aprovada a uma máquina ativa, com data de início; o sistema recusa versões que não estejam aprovadas.",
    testes: ["test_atribuicao_regras_rn09_rn10", "test_atribuicao_agendada_nao_e_vigente_ainda", "test_rn09_so_versoes_aprovadas_e_maquinas_ativas", "test_rn10_uma_atribuicao_aberta_por_maquina_e_receita"] },
  { id: "RF19", modulo: "Atribuição", prio: "E", uc: "UC10", texto: "O Técnico de Processo deve poder revogar uma atribuição, definindo a data de fim.",
    testes: ["test_revogar_atribuicao_rn11", "test_rn11_atribuicao_so_se_termina", "test_nao_se_obsoleta_nem_revoga_com_lote_em_curso"] },
  { id: "RF20", modulo: "Produção", prio: "E", uc: "UC11", texto: "O Operador deve poder consultar, para cada máquina, a receita vigente e os respetivos parâmetros, com os valores nominais e os limites.",
    testes: ["test_operador_chega_a_receita_da_maquina_em_poucos_cliques_rnf03", "test_ecra_do_operador_no_tablet_tem_alvos_grandes_e_nao_transborda", "test_consultas_devolvem_o_esperado"] },
  { id: "RF21", modulo: "Produção", prio: "E", uc: "UC12", texto: "O Operador deve poder iniciar um lote numa máquina com receita vigente, indicando o código do lote; o sistema recusa o início sem atribuição vigente, com a máquina fora de serviço ou com outro lote em curso.",
    testes: ["test_operador_regras_rn12_rn13_rn14", "test_codigo_de_lote_sugerido_segue_a_sequencia", "test_nao_se_inicia_lote_em_maquina_em_manutencao_nem_com_atribuicao_terminada", "test_rn12_execucao_exige_atribuicao_vigente", "test_rn12_um_lote_em_curso_por_maquina"] },
  { id: "RF22", modulo: "Produção", prio: "E", uc: "UC12", texto: "O Operador deve poder concluir um lote, indicando a quantidade produzida, ou interrompê-lo, indicando o motivo.",
    testes: ["test_interromper_lote_exige_motivo", "test_concluir_lote_pede_quantidade_e_confirmacao", "test_rn13_conclusao_exige_quantidade", "test_rn13_execucao_terminada_nao_se_altera"] },
  { id: "RF23", modulo: "Produção", prio: "I", uc: "UC12, UC14", texto: "O sistema deve listar os lotes com pesquisa por código e filtros por estado, máquina e período.",
    testes: ["test_lotes_pesquisa_e_filtros_rf23", "test_csv_de_lotes_e_da_auditoria"] },
  { id: "RF24", modulo: "Auditoria", prio: "E", uc: "UC14", texto: "O Aprovador e o Administrador devem poder consultar a auditoria e filtrá-la por utilizador, entidade, ação e período.",
    testes: ["test_auditoria_filtros_e_paginas"] },
  { id: "RF25", modulo: "Auditoria", prio: "E", uc: "UC05, UC14", texto: "O sistema deve permitir consultar o histórico de versões de uma receita, com o estado, quem criou e quem decidiu.",
    testes: ["test_pagina_da_receita_mostra_o_historico_de_versoes_rf25", "test_consultas_devolvem_o_esperado"] },
  { id: "RF26", modulo: "Auditoria", prio: "E", uc: "Todos", texto: "O sistema deve registar automaticamente na auditoria as ações relevantes, com o utilizador, a data e a hora, a ação e a entidade.",
    testes: ["test_ciclo_completo_da_receita_ao_lote", "test_bloqueio_apos_cinco_tentativas_falhadas", "test_editar_estado_da_maquina_fica_na_auditoria", "test_rn15_auditoria_so_se_insere", "test_registos_de_auditoria_nao_se_alteram_nem_apagam"] },
  { id: "RF27", modulo: "Auditoria", prio: "E", uc: "UC14", texto: "O sistema deve mostrar, para cada lote, a máquina, a versão da receita usada, quem a aprovou e quando, e os valores em vigor (rastreabilidade).",
    testes: ["test_ciclo_completo_da_receita_ao_lote", "test_consultas_devolvem_o_esperado", "test_ciclo_de_vida_completo_numa_transacao", "test_pdf_da_ficha_e_do_lote"] },
  { id: "RF28", modulo: "Exportação", prio: "D", uc: "UC15", texto: "O sistema deve exportar para CSV as versões, os lotes e a auditoria, num formato que abre bem no Excel em português.",
    testes: ["test_csv_da_versao", "test_csv_de_lotes_e_da_auditoria", "test_csv_tem_bom_ponto_e_virgula_e_virgula_decimal"] },
  { id: "RF29", modulo: "Exportação", prio: "D", uc: "UC15", texto: "O sistema deve exportar para PDF a ficha de uma versão e o relatório de um lote.",
    testes: ["test_pdf_da_ficha_e_do_lote"] },
];

// ---------------------------------------------------------------- requisitos não funcionais
// estado: "medido" (há medição), "testado" (há teste automático), "parcial", "por verificar"
const RNF = [
  { id: "RNF01", cat: "Desempenho", texto: "Listagens e pesquisas respondem em menos de 2 s com 10 000 versões de receita e 100 000 execuções.",
    verif: "Medição com 10 007 versões, 100 007 lotes e 300 030 registos de auditoria (secção {sec:desempenho})", estado: "medido", testes: [] },
  { id: "RNF02", cat: "Desempenho", texto: "Gravar uma versão com até 50 parâmetros demora menos de 3 s.",
    verif: "Medição da gravação de 50 parâmetros com os gatilhos ativos (secção {sec:desempenho})", estado: "medido", testes: [] },
  { id: "RNF03", cat: "Usabilidade", texto: "O Operador chega à receita vigente da sua máquina em, no máximo, 3 cliques depois de iniciar sessão.",
    verif: "Teste no navegador que conta os cliques: 1 pelo início e 2 pelo menu", estado: "testado", testes: ["test_operador_chega_a_receita_da_maquina_em_poucos_cliques_rnf03"] },
  { id: "RNF04", cat: "Usabilidade", texto: "Um Técnico de Processo cria e submete uma versão de 10 parâmetros em menos de 5 minutos.",
    verif: "Depende de pessoas: ainda não foi medido com utilizadores reais", estado: "por verificar", testes: [] },
  { id: "RNF05", cat: "Disponibilidade", texto: "O sistema está disponível durante os turnos de produção (meta de 99%) e as manutenções fazem-se fora dos turnos.",
    verif: "Só se mede em exploração, com registo da disponibilidade; não se aplica a um protótipo", estado: "por verificar", testes: [] },
  { id: "RNF06", cat: "Fiabilidade", texto: "As operações que fazem várias gravações (criar uma versão com cópia, aprovar, atribuir, concluir um lote) são transacionais: ou ficam completas ou não alteram nada.",
    verif: "Teste com uma falha provocada na última gravação", estado: "testado", testes: ["test_falha_a_meio_de_uma_operacao_nao_deixa_nada_gravado_rnf06", "test_ciclo_de_vida_completo_numa_transacao"] },
  { id: "RNF07", cat: "Integridade", texto: "A própria base de dados impõe as chaves, as restrições e as regras de negócio, independentemente da aplicação.",
    verif: "51 testes que tentam gravar dados inválidos diretamente na base de dados", estado: "testado", testes: ["test_numero_de_gatilhos_vistas_e_restricoes", "test_rn01_transicoes_proibidas", "test_rn07_limites_absolutos_e_coerencia", "test_rn15_auditoria_so_se_insere"] },
  { id: "RNF08", cat: "Manutenibilidade", texto: "O código está organizado em camadas, comentado e guardado em Git, com alterações submetidas com regularidade.",
    verif: "Revisão do repositório (capítulo {sec:git})", estado: "por verificar", testes: [] },
  { id: "RNF09", cat: "Escalabilidade", texto: "Acrescentar máquinas, parâmetros e receitas não obriga a alterar o modelo de dados.",
    verif: "A medição de desempenho acrescentou 1 000 receitas, 45 máquinas e 51 parâmetros sem mudar a estrutura", estado: "medido", testes: [] },
  { id: "RNF10", cat: "Portabilidade", texto: "Funciona nos navegadores atuais (Chrome, Edge e Firefox), sem instalar nada no cliente.",
    verif: "Testado no Chrome; o Edge usa o mesmo motor. O Firefox não foi experimentado", estado: "parcial", testes: ["test_paginas_carregam_sem_erros_na_consola_nem_violacoes_de_csp", "test_ecras_pequenos_nao_transbordam_na_horizontal"] },
  { id: "RNF11", cat: "Idioma", texto: "Interface em português de Portugal, com datas em dd/mm/aaaa, horas no formato de 24 horas, vírgula decimal e unidades do sistema internacional.",
    verif: "Testes dos formatos de datas e números e revisão dos ecrãs", estado: "testado", testes: ["test_formatos_de_data", "test_fmt_num_usa_virgula_e_tira_zeros_inuteis", "test_parse_decimal_aceita_virgula_e_ponto"] },
  { id: "RNF12", cat: "Testabilidade", texto: "Cada requisito essencial tem pelo menos um caso de teste associado.",
    verif: "Matriz de rastreabilidade (capítulo {sec:rastreabilidade}), verificada ao gerar este documento", estado: "testado", testes: [] },
];

// ---------------------------------------------------------------- requisitos de segurança
const RS = [
  { id: "RS01", texto: "Nenhuma funcionalidade é acessível sem autenticação.", mec: "Verificação da sessão em todos os pedidos (`carregar_utilizador`) e decorador `requer` em cada página",
    testes: ["test_paginas_pedem_autenticacao", "test_proximo_so_aceita_caminhos_locais"] },
  { id: "RS02", texto: "As palavras-passe só se guardam depois de transformadas num resumo criptográfico com sal (bcrypt); nunca em texto simples nem nos registos do sistema.", mec: "Coluna `password_hash` (bcrypt, custo 12)",
    testes: ["test_resumo_da_palavra_passe_e_bcrypt_e_nao_o_texto"] },
  { id: "RS03", texto: "A palavra-passe tem pelo menos 10 caracteres, com letras e números. Depois de 5 tentativas falhadas seguidas, a conta fica bloqueada durante 15 minutos.", mec: "Colunas `tentativas_falhadas` e `bloqueado_ate`; regras no serviço de acesso",
    testes: ["test_bloqueio_apos_cinco_tentativas_falhadas", "test_alterar_a_propria_palavra_passe", "test_utilizadores_validacoes"] },
  { id: "RS04", texto: "O acesso a cada funcionalidade depende do perfil e é verificado no servidor em cada pedido. Esconder um botão não chega.", mec: "Matriz de permissões em `seguranca.py` e decorador `requer`",
    testes: ["test_matriz_de_permissoes_get", "test_acoes_proibidas_dao_403_e_nao_gravam", "test_menu_so_mostra_o_que_o_perfil_pode_usar"] },
  { id: "RS05", texto: "Segregação de funções: quem cria uma versão não a pode aprovar nem rejeitar.", mec: "Restrição CHECK `ck_rn04_criador_diferente_aprovador` e verificação no serviço",
    testes: ["test_rn04_criador_nao_aprova", "test_quem_criou_a_versao_nao_a_aprova_rn04"] },
  { id: "RS06", texto: "A sessão termina ao fim de 30 minutos de inatividade (valor configurável) e deixa de valer quando o utilizador sai. O identificador da sessão muda ao entrar.", mec: "Cookie de sessão assinado, com validade renovada a cada pedido",
    testes: ["test_sessao_expira_por_inatividade", "test_sessao_dentro_do_prazo_continua", "test_sair_faz_post_e_apaga_a_sessao", "test_id_de_sessao_muda_ao_entrar"] },
  { id: "RS07", texto: "Toda a comunicação entre cliente e servidor é cifrada (HTTPS, com TLS 1.2 ou superior).", mec: "Certificado no servidor ou no proxy inverso; com `GESREC_HTTPS=1` o cookie passa a `Secure` e envia-se o cabeçalho HSTS",
    testes: [], nota: "Configuração de instalação; não se testa em desenvolvimento, que usa HTTP local." },
  { id: "RS08", texto: "Proteção contra injeção de SQL: consultas parametrizadas e validação de todos os dados recebidos no servidor.", mec: "Camada de acesso a dados (`db.py`) com parâmetros; `like()` neutraliza `%` e `_`",
    testes: ["test_pesquisas_resistem_a_injecao_de_sql", "test_curingas_do_like_nao_devolvem_tudo", "test_identificadores_invalidos_dao_404", "test_like_neutraliza_curingas"] },
  { id: "RS09", texto: "Privilégios mínimos: a aplicação liga-se à base de dados com uma conta própria, sem permissão para criar, alterar ou apagar tabelas.", mec: "Conta `gesrec_app` com `GRANT` limitados (secção {sec:grants})",
    testes: ["test_conta_da_aplicacao_tem_privilegios_minimos", "test_registos_de_auditoria_nao_se_alteram_nem_apagam"] },
  { id: "RS10", texto: "As versões que já não estão em rascunho e os registos de auditoria não se podem alterar nem apagar.", mec: "Gatilhos `trg_versao_receita_bu`, `trg_versao_parametro_*` e `trg_auditoria_*`",
    testes: ["test_rn02_versoes_fora_do_rascunho_ficam_fixas", "test_rn15_auditoria_so_se_insere", "test_registos_de_auditoria_nao_se_alteram_nem_apagam"] },
  { id: "RS11", texto: "Ficam auditados o início de sessão, as falhas de autenticação, as mudanças de perfil e as mudanças de estado das versões.", mec: "Tabela `auditoria`, escrita na mesma transação da operação",
    testes: ["test_bloqueio_apos_cinco_tentativas_falhadas", "test_utilizadores_validacoes", "test_ciclo_completo_da_receita_ao_lote"] },
  { id: "RS12", texto: "Proteção de dados pessoais (RGPD): guardam-se apenas o nome, o nome de utilizador e o e-mail. Só o Administrador vê a lista de utilizadores e os e-mails; os outros perfis veem apenas o nome de quem agiu. Os utilizadores desativam-se em vez de se apagarem, para manter a rastreabilidade.", mec: "Coluna `ativo`, permissões do perfil e chaves estrangeiras sem apagamento em cascata",
    testes: ["test_matriz_de_permissoes_get", "test_rn16_nao_se_apagam_dados_com_historico"] },
  { id: "RS13", texto: "Proteção contra pedidos forjados (CSRF): todo o pedido que altera dados leva um código associado à sessão.", mec: "Código CSRF em cada formulário e verificação antes de cada pedido de escrita",
    testes: ["test_post_sem_codigo_csrf_e_recusado", "test_post_com_codigo_csrf_errado_e_recusado", "test_login_tambem_exige_csrf", "test_codigo_csrf_aceite_no_cabecalho"] },
  { id: "RS14", texto: "Cabeçalhos de segurança e política de conteúdo restritiva (sem código nem estilos embutidos); o texto escrito pelos utilizadores aparece sempre escapado.", mec: "`Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy` e `Permissions-Policy`; modelos Jinja com escape automático",
    testes: ["test_cabecalhos_de_seguranca", "test_paginas_sem_estilos_nem_scripts_inline", "test_texto_do_utilizador_aparece_escapado", "test_paginas_carregam_sem_erros_na_consola_nem_violacoes_de_csp"] },
  { id: "RS15", texto: "Os ficheiros CSV não executam fórmulas quando abertos no Excel (injeção de fórmulas).", mec: "Células que começam por `=`, `+`, `-`, `@` ou tabulação levam uma plica à frente; números negativos não se alteram",
    testes: ["test_csv_neutraliza_formulas", "test_csv_neutraliza_formulas_em_nomes_de_parametros", "test_csv_nao_estraga_numeros_negativos"] },
  { id: "RS16", texto: "Os pedidos têm tamanho máximo (256 KB), os erros não mostram detalhes internos ao utilizador e o ecrã de entrada não revela contas nem palavras-passe (a nota de demonstração só aparece com `GESREC_DEMO=1`).", mec: "`MAX_CONTENT_LENGTH`, páginas de erro próprias e nota de demonstração opcional",
    testes: ["test_pedido_demasiado_grande_e_recusado", "test_erro_de_regra_nao_mostra_detalhes_internos", "test_ecra_de_entrada_so_mostra_contas_e_palavra_passe_em_modo_de_demonstracao"] },
];

// ---------------------------------------------------------------- requisitos de sistema
const RSIS = [
  { id: "RSis01", cat: "Arquitetura", texto: "Aplicação web em três camadas (apresentação, lógica de negócio e dados), com a lógica a correr no servidor.", como: "Pastas `vistas/` (rotas e modelos), `servicos/` (regras) e `db.py` (acesso à base de dados)" },
  { id: "RSis02", cat: "Base de dados", texto: "MySQL 8.0.16 ou superior (a primeira versão que aplica as restrições CHECK), com o motor InnoDB e a codificação utf8mb4, gerido no MySQL Workbench.", como: "Script `db/gesrec_schema.sql`; testado em MySQL 8.0.46" },
  { id: "RSis03", cat: "Servidor", texto: "Linux ou Windows Server, com pelo menos (valores indicativos) 2 processadores, 4 GB de memória e 20 GB de disco.", como: "A medição de desempenho correu numa máquina de 2 processadores" },
  { id: "RSis04", cat: "Clientes", texto: "Computadores e tablets com Chrome, Edge ou Firefox atualizados e ecrã de, pelo menos, 1024×768.", como: "Testes de ecrã a 1024×768 e a 390 px de largura" },
  { id: "RSis05", cat: "Rede", texto: "Funciona na rede local da fábrica, sem precisar de acesso à Internet; HTTPS com certificado interno.", como: "Os tipos de letra vêm com a aplicação; não há recursos externos" },
  { id: "RSis06", cat: "Cópias de segurança", texto: "Cópia completa diária da base de dados, guardada durante 30 dias, com restauro testado e acesso reservado ao Administrador.", como: "Procedimento de instalação; fora do código" },
  { id: "RSis07", cat: "Relógio", texto: "O relógio do servidor é sincronizado por NTP, porque a auditoria depende de datas e horas fiáveis.", como: "Procedimento de instalação; fora do código" },
  { id: "RSis08", cat: "Integração com máquinas", texto: "O envio da receita à máquina é simulado; a lógica fica isolada num módulo, para no futuro se poder ligar a um PLC por OPC UA sem mexer no resto.", como: "Página «Enviar às máquinas (simulado)» e módulo `exportacao`" },
  { id: "RSis09", cat: "Desenvolvimento", texto: "Código guardado no Git; os ficheiros SQL da base de dados também ficam versionados e executam-se de raiz (estrutura e dados de exemplo).", como: "Repositório Git (capítulo {sec:git}); `carregar_bd.py` volta a criar a base de dados de raiz" },
];

// ---------------------------------------------------------------- requisitos de interface
const RI = [
  { id: "RI01", tipo: "Utilizador", prio: "E", texto: "Interface web que se adapta ao tamanho do ecrã, utilizável em computador e em tablet com ecrã tátil.", testes: ["test_ecra_do_operador_no_tablet_tem_alvos_grandes_e_nao_transborda", "test_ecras_pequenos_nao_transbordam_na_horizontal"] },
  { id: "RI02", tipo: "Utilizador", prio: "E", texto: "O menu adapta-se ao perfil: as opções que não são permitidas não aparecem.", testes: ["test_menu_so_mostra_o_que_o_perfil_pode_usar"] },
  { id: "RI03", tipo: "Utilizador", prio: "E", texto: "O ecrã do Operador é simplificado: máquina e receita vigente em destaque, botões grandes (mínimo de 44 px) e valores nominais com os limites à vista.", testes: ["test_ecra_do_operador_no_tablet_tem_alvos_grandes_e_nao_transborda"] },
  { id: "RI04", tipo: "Utilizador", prio: "E", texto: "O editor de versões é uma tabela de parâmetros, com validação imediata de mínimo ≤ nominal ≤ máximo e o erro assinalado junto ao campo.", testes: ["test_editor_assinala_valores_invalidos_na_hora"] },
  { id: "RI05", tipo: "Utilizador", prio: "I", texto: "Os estados das versões, das máquinas e dos lotes aparecem em texto e em cor, nunca só em cor.", testes: ["test_contraste_do_texto_principal"] },
  { id: "RI06", tipo: "Utilizador", prio: "I", texto: "As ações que não se desfazem (submeter, aprovar, rejeitar, obsoletar, revogar, concluir) pedem confirmação.", testes: ["test_concluir_lote_pede_quantidade_e_confirmacao", "test_rejeitar_versao_exige_comentario_e_confirmacao", "test_dialogo_fecha_com_escape_sem_executar_a_acao"] },
  { id: "RI07", tipo: "Utilizador", prio: "I", texto: "As mensagens de erro estão em português claro e dizem o que é preciso corrigir.", testes: ["test_login_errado_da_sempre_a_mesma_mensagem", "test_erro_de_regra_nao_mostra_detalhes_internos"] },
  { id: "RI08", tipo: "Utilizador", prio: "I", texto: "A comparação de versões mostra as duas lado a lado, com as diferenças realçadas.", testes: ["test_comparar_versoes"] },
  { id: "RI09", tipo: "Utilizador", prio: "I", texto: "As listagens têm pesquisa, filtros e paginação; a ordem é fixa em cada listagem.", testes: ["test_paginacao", "test_lotes_pesquisa_e_filtros_rf23", "test_auditoria_filtros_e_paginas"] },
  { id: "RI10", tipo: "Utilizador", prio: "I", texto: "Contraste e tamanho de letra legíveis num ambiente industrial (contraste WCAG AA e letra de pelo menos 14 px); o foco do teclado é visível.", testes: ["test_contraste_do_texto_principal", "test_letra_visivel_nunca_fica_abaixo_de_14_px_ri10", "test_foco_do_teclado_fica_visivel_e_ha_ligacao_para_saltar"] },
  { id: "RI11", tipo: "Equipamento", prio: "D", texto: "O campo do código de lote aceita um leitor de código de barras (que funciona como um teclado).", testes: ["test_ecra_do_operador_abre_no_topo_com_o_foco_no_codigo_do_lote"] },
  { id: "RI12", tipo: "Programas", prio: "D", texto: "A exportação gera PDF e CSV (UTF-8 com marca de ordem, ponto e vírgula como separador, para abrir bem no Excel em português).", testes: ["test_csv_tem_bom_ponto_e_virgula_e_virgula_decimal", "test_pdf_da_ficha_e_do_lote"] },
  { id: "RI13", tipo: "Comunicação", prio: "I", texto: "O envio da receita à máquina é simulado: o sistema mostra o conjunto de parâmetros que seria enviado e regista a ação; a interface fica preparada para uma futura ligação por OPC UA.", testes: ["test_envio_simulado_para_a_maquina"] },
];

// ---------------------------------------------------------------- regras de negócio
const RN = [
  { id: "RN01", regra: "Uma versão nasce em rascunho. As transições permitidas são: Rascunho → Em revisão → Aprovada ou Rejeitada; Aprovada → Obsoleta. Não há outras.",
    onde: "Gatilhos `trg_versao_receita_bi` e `trg_versao_receita_bu`; CHECK `ck_rn01_decisao_com_aprovador`", testes: ["test_rn01_versao_nasce_em_rascunho", "test_rn01_transicoes_proibidas", "test_rn01_ciclo_completo_permitido"] },
  { id: "RN02", regra: "Só as versões em rascunho têm parâmetros editáveis; nas outras os valores e a decisão não se alteram.",
    onde: "Gatilhos de `versao_parametro` (`bi`, `bu`, `bd`) e `trg_versao_receita_bu`", testes: ["test_rn02_nao_se_altera_parametro_de_versao_aprovada", "test_rn02_versoes_fora_do_rascunho_ficam_fixas", "test_rn02_rascunho_edita_se_normalmente"] },
  { id: "RN03", regra: "O número da versão é sequencial dentro de cada receita (1, 2, 3, …), é dado pela base de dados e não se repete nem se altera.",
    onde: "`trg_versao_receita_bi`, `trg_versao_receita_bu`, UNIQUE `uq_versao_numero`, CHECK `ck_rn03_numero_positivo`", testes: ["test_rn03_numeracao_sequencial_e_identidade_fixa"] },
  { id: "RN04", regra: "Quem cria uma versão não a pode aprovar nem rejeitar.",
    onde: "CHECK `ck_rn04_criador_diferente_aprovador`; verificação no serviço", testes: ["test_rn04_criador_nao_aprova", "test_quem_criou_a_versao_nao_a_aprova_rn04"] },
  { id: "RN05", regra: "Uma rejeição precisa de comentário e uma obsolescência precisa de motivo.",
    onde: "CHECK `ck_rn05_rejeicao_com_comentario` e `ck_rn05_obsolescencia_com_motivo`", testes: ["test_rn05_rejeicao_exige_comentario_e_obsolescencia_exige_motivo", "test_rejeicao_exige_comentario_rn05"] },
  { id: "RN06", regra: "Uma versão só pode ser submetida se tiver pelo menos um parâmetro.",
    onde: "`trg_versao_receita_bu`", testes: ["test_rn06_submeter_exige_parametros", "test_submeter_sem_parametros_e_recusado_rn06"] },
  { id: "RN07", regra: "Em cada parâmetro de uma versão, mínimo ≤ nominal ≤ máximo, dentro dos limites absolutos do parâmetro quando existem.",
    onde: "CHECK `ck_rn07_min_nominal_max`; gatilhos `trg_versao_parametro_bi` e `trg_versao_parametro_bu`", testes: ["test_rn07_limites_absolutos_e_coerencia", "test_editor_recusa_valores_invalidos_e_nao_grava_nada"] },
  { id: "RN08", regra: "Um parâmetro aparece, no máximo, uma vez em cada versão.",
    onde: "Chave primária (`id_versao`, `id_parametro`); `trg_versao_parametro_bu`", testes: ["test_rn08_parametro_so_uma_vez_por_versao"] },
  { id: "RN09", regra: "Só se atribuem a máquinas versões aprovadas, e só a máquinas ativas.",
    onde: "`trg_atribuicao_bi`", testes: ["test_rn09_so_versoes_aprovadas_e_maquinas_ativas", "test_atribuicao_regras_rn09_rn10"] },
  { id: "RN10", regra: "Para a mesma máquina e a mesma receita só pode haver uma atribuição em aberto (sem data de fim).",
    onde: "`trg_atribuicao_bi`", testes: ["test_rn10_uma_atribuicao_aberta_por_maquina_e_receita", "test_atribuicao_regras_rn09_rn10"] },
  { id: "RN11", regra: "Quando uma versão passa a obsoleta, as suas atribuições em aberto terminam. Uma atribuição, depois de criada, só se pode terminar; não se altera.",
    onde: "`trg_versao_receita_au` e `trg_atribuicao_bu`; CHECK `ck_atribuicao_datas`", testes: ["test_rn11_obsoletar_termina_atribuicoes_em_aberto", "test_rn11_atribuicao_so_se_termina", "test_revogar_atribuicao_rn11", "test_obsoletar_termina_atribuicoes_rn11"] },
  { id: "RN12", regra: "Um lote só começa com uma atribuição vigente de uma versão aprovada, numa máquina ativa e sem outro lote em curso.",
    onde: "`trg_execucao_bi`", testes: ["test_rn12_execucao_exige_atribuicao_vigente", "test_rn12_um_lote_em_curso_por_maquina", "test_rn12_execucao_recusada_em_maquina_fora_de_servico", "test_operador_regras_rn12_rn13_rn14"] },
  { id: "RN13", regra: "Um lote começa em curso e termina concluído ou interrompido, com data de fim; concluir exige a quantidade; depois de terminado já não se altera.",
    onde: "CHECK `ck_rn13_fim_consistente`, `ck_execucao_datas` e `ck_execucao_quantidade`; `trg_execucao_bu`", testes: ["test_rn13_execucao_terminada_nao_se_altera", "test_rn13_conclusao_exige_quantidade", "test_interromper_lote_exige_motivo"] },
  { id: "RN14", regra: "Cada código de lote identifica uma só execução.",
    onde: "UNIQUE `uq_execucao_lote`", testes: ["test_rn14_codigo_de_lote_unico"] },
  { id: "RN15", regra: "Os registos de auditoria só se inserem; não se alteram nem se apagam.",
    onde: "`trg_auditoria_bu` e `trg_auditoria_bd`; a conta da aplicação só tem `SELECT` e `INSERT`", testes: ["test_rn15_auditoria_so_se_insere", "test_registos_de_auditoria_nao_se_alteram_nem_apagam"] },
  { id: "RN16", regra: "Máquinas, parâmetros, receitas e utilizadores que já têm histórico desativam-se; não se apagam. Um parâmetro desativado não entra em versões novas.",
    onde: "Colunas `ativo` e `estado`; chaves estrangeiras sem apagamento em cascata; `trg_versao_parametro_bi`", testes: ["test_rn16_nao_se_apagam_dados_com_historico", "test_rn16_parametro_desativado_nao_entra_em_versoes"] },
];

// Regras que só a aplicação impõe (a base de dados permite-as)
const REGRAS_APLICACAO = [
  "Não se obsoleta uma versão nem se revoga uma atribuição enquanto houver um lote em curso nessa atribuição.",
  "Não se desativa uma receita com atribuições em aberto, e uma receita desativada não aceita versões novas.",
  "Qualquer Operador pode concluir ou interromper um lote em curso (troca de turno); a auditoria regista quem o fez.",
  "Qualquer Técnico de Processo pode editar um rascunho de outro Técnico.",
  "Concluir um lote exige uma quantidade inteira positiva; interromper exige um motivo.",
  "O Administrador não se pode desativar nem mudar o próprio perfil.",
];

// ---------------------------------------------------------------- validação
function validar() {
  const todos = [...RF, ...RNF, ...RS, ...RI, ...RN];
  const falhas = [];
  for (const r of todos) for (const t of r.testes || []) if (!NOMES.has(t)) falhas.push(`${r.id}: teste inexistente ${t}`);
  for (const r of RF) if (r.prio === "E" && r.testes.length === 0) falhas.push(`${r.id}: requisito essencial sem teste`);
  for (const r of RN) if (r.testes.length === 0) falhas.push(`${r.id}: regra sem teste`);
  for (const r of RS) if (r.testes.length === 0 && !r.nota) falhas.push(`${r.id}: requisito de segurança sem teste`);
  if (falhas.length) throw new Error("Rastreabilidade inválida:\n  " + falhas.join("\n  "));
}
validar();

module.exports = { RF, RNF, RS, RSIS, RI, RN, REGRAS_APLICACAO, NOMES, T };
