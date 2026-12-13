-- =====================================================================
-- GesRec: gestão de receitas de máquina
-- Base de dados para MySQL 8.0.16 ou superior (a primeira versão que
-- aplica as restrições CHECK), para abrir no MySQL Workbench.
--
-- Como usar: File > Open SQL Script, escolher este ficheiro e executar
-- tudo (ícone do raio). ATENÇÃO: apaga e volta a criar a base de dados
-- gesrec, por isso o que lá estiver perde-se.
--
-- Secções:
--   1. Base de dados
--   2. Tabelas (9 tabelas, 2 ligações N:N)
--   3. Gatilhos (12)
--   4. Vistas (3)
--   5. Dados de exemplo
--   6. Conta da aplicação, com privilégios mínimos
--   7. Consultas de demonstração (Q1 a Q8)
--   8. Testes às regras de negócio (em comentário; T1 a T8)
--
-- Nos nomes dos gatilhos: bi = antes de inserir, bu = antes de atualizar,
-- bd = antes de apagar, au = depois de atualizar.
-- Contas de demonstração: ver a secção 5 (palavra-passe GesRec2026!).
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Base de dados
-- ---------------------------------------------------------------------
SET NAMES utf8mb4;
DROP DATABASE IF EXISTS gesrec;
CREATE DATABASE gesrec CHARACTER SET utf8mb4;
USE gesrec;

-- ---------------------------------------------------------------------
-- 2. Tabelas
-- ---------------------------------------------------------------------

-- Contas da aplicação. O perfil define o que cada utilizador pode fazer.
-- Nunca se apagam (RN16): desativam-se.
CREATE TABLE utilizador (
  id_utilizador       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nome                VARCHAR(100) NOT NULL,
  username            VARCHAR(30)  NOT NULL,
  email               VARCHAR(120) NOT NULL,
  password_hash       VARCHAR(255) NOT NULL,
  perfil              ENUM('OPERADOR','TECNICO','APROVADOR','ADMIN') NOT NULL,
  ativo               BOOLEAN      NOT NULL DEFAULT TRUE,
  tentativas_falhadas TINYINT UNSIGNED NOT NULL DEFAULT 0,
  bloqueado_ate       DATETIME     NULL,
  criado_em           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_utilizador PRIMARY KEY (id_utilizador),
  CONSTRAINT uq_utilizador_username UNIQUE (username),
  CONSTRAINT uq_utilizador_email UNIQUE (email),
  CONSTRAINT ck_utilizador_username CHECK (CHAR_LENGTH(username) >= 3)
) ENGINE=InnoDB;

-- Equipamentos onde as receitas são executadas.
CREATE TABLE maquina (
  id_maquina  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo      VARCHAR(20)  NOT NULL,
  designacao  VARCHAR(100) NOT NULL,
  tipo        VARCHAR(50)  NOT NULL,
  localizacao VARCHAR(80)  NULL,
  estado      ENUM('ATIVA','EM_MANUTENCAO','INATIVA') NOT NULL DEFAULT 'ATIVA',
  CONSTRAINT pk_maquina PRIMARY KEY (id_maquina),
  CONSTRAINT uq_maquina_codigo UNIQUE (codigo)
) ENGINE=InnoDB;

-- Catálogo de parâmetros de processo, com limites absolutos opcionais.
CREATE TABLE parametro (
  id_parametro   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nome           VARCHAR(60)  NOT NULL,
  unidade        VARCHAR(15)  NOT NULL,
  limite_abs_min DECIMAL(12,3) NULL,
  limite_abs_max DECIMAL(12,3) NULL,
  ativo          BOOLEAN      NOT NULL DEFAULT TRUE,
  CONSTRAINT pk_parametro PRIMARY KEY (id_parametro),
  CONSTRAINT uq_parametro_nome UNIQUE (nome),
  CONSTRAINT ck_parametro_limites CHECK
    (limite_abs_min IS NULL OR limite_abs_max IS NULL OR limite_abs_min <= limite_abs_max)
) ENGINE=InnoDB;

-- Cabeçalho da receita. Os valores ficam nas versões.
CREATE TABLE receita (
  id_receita INT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo     VARCHAR(20)  NOT NULL,
  nome       VARCHAR(100) NOT NULL,
  produto    VARCHAR(100) NOT NULL,
  descricao  VARCHAR(300) NULL,
  ativo      BOOLEAN      NOT NULL DEFAULT TRUE,
  criada_em  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_receita PRIMARY KEY (id_receita),
  CONSTRAINT uq_receita_codigo UNIQUE (codigo)
) ENGINE=InnoDB;

-- A receita num dado momento. Tem estado, criador e, depois da decisão, aprovador.
CREATE TABLE versao_receita (
  id_versao            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_receita           INT UNSIGNED NOT NULL,
  numero_versao        SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  estado               ENUM('RASCUNHO','EM_REVISAO','APROVADA','REJEITADA','OBSOLETA')
                       NOT NULL DEFAULT 'RASCUNHO',
  notas                VARCHAR(300) NULL,
  id_criador           INT UNSIGNED NOT NULL,
  criada_em            DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  submetida_em         DATETIME     NULL,
  id_aprovador         INT UNSIGNED NULL,
  decidida_em          DATETIME     NULL,
  comentario_decisao   VARCHAR(300) NULL,
  obsoleta_em          DATETIME     NULL,
  motivo_obsolescencia VARCHAR(300) NULL,
  CONSTRAINT pk_versao_receita PRIMARY KEY (id_versao),
  CONSTRAINT uq_versao_numero UNIQUE (id_receita, numero_versao),
  CONSTRAINT fk_versao_receita FOREIGN KEY (id_receita) REFERENCES receita (id_receita),
  CONSTRAINT fk_versao_criador FOREIGN KEY (id_criador) REFERENCES utilizador (id_utilizador),
  CONSTRAINT fk_versao_aprovador FOREIGN KEY (id_aprovador) REFERENCES utilizador (id_utilizador),
  CONSTRAINT ck_rn03_numero_positivo CHECK (numero_versao >= 1),
  CONSTRAINT ck_rn04_criador_diferente_aprovador CHECK
    (id_aprovador IS NULL OR id_aprovador <> id_criador),
  CONSTRAINT ck_rn01_decisao_com_aprovador CHECK
    ((estado IN ('RASCUNHO','EM_REVISAO') AND id_aprovador IS NULL)
     OR (estado IN ('APROVADA','REJEITADA','OBSOLETA') AND id_aprovador IS NOT NULL)),
  CONSTRAINT ck_rn05_rejeicao_com_comentario CHECK
    (estado <> 'REJEITADA' OR CHAR_LENGTH(TRIM(COALESCE(comentario_decisao, ''))) > 0),
  CONSTRAINT ck_rn05_obsolescencia_com_motivo CHECK
    (estado <> 'OBSOLETA' OR CHAR_LENGTH(TRIM(COALESCE(motivo_obsolescencia, ''))) > 0)
) ENGINE=InnoDB;

-- Ligação N:N entre versão e parâmetro: os valores de cada parâmetro numa versão.
CREATE TABLE versao_parametro (
  id_versao     INT UNSIGNED  NOT NULL,
  id_parametro  INT UNSIGNED  NOT NULL,
  valor_nominal DECIMAL(12,3) NOT NULL,
  valor_min     DECIMAL(12,3) NOT NULL,
  valor_max     DECIMAL(12,3) NOT NULL,
  CONSTRAINT pk_versao_parametro PRIMARY KEY (id_versao, id_parametro),
  CONSTRAINT fk_vp_versao FOREIGN KEY (id_versao) REFERENCES versao_receita (id_versao),
  CONSTRAINT fk_vp_parametro FOREIGN KEY (id_parametro) REFERENCES parametro (id_parametro),
  CONSTRAINT ck_rn07_min_nominal_max CHECK
    (valor_min <= valor_nominal AND valor_nominal <= valor_max)
) ENGINE=InnoDB;

-- Ligação N:N entre máquina e versão: o período em que a versão vigora na máquina.
CREATE TABLE atribuicao (
  id_atribuicao INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_maquina    INT UNSIGNED NOT NULL,
  id_versao     INT UNSIGNED NOT NULL,
  id_atribuidor INT UNSIGNED NOT NULL,
  data_inicio   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  data_fim      DATETIME     NULL,
  CONSTRAINT pk_atribuicao PRIMARY KEY (id_atribuicao),
  CONSTRAINT fk_atribuicao_maquina FOREIGN KEY (id_maquina) REFERENCES maquina (id_maquina),
  CONSTRAINT fk_atribuicao_versao FOREIGN KEY (id_versao) REFERENCES versao_receita (id_versao),
  CONSTRAINT fk_atribuicao_atribuidor FOREIGN KEY (id_atribuidor) REFERENCES utilizador (id_utilizador),
  CONSTRAINT ck_atribuicao_datas CHECK (data_fim IS NULL OR data_fim >= data_inicio)
) ENGINE=InnoDB;

-- Produção de um lote numa máquina, ao abrigo de uma atribuição.
CREATE TABLE execucao (
  id_execucao   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  codigo_lote   VARCHAR(30)  NOT NULL,
  id_atribuicao INT UNSIGNED NOT NULL,
  id_operador   INT UNSIGNED NOT NULL,
  inicio        DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fim           DATETIME     NULL,
  estado        ENUM('EM_CURSO','CONCLUIDA','INTERROMPIDA') NOT NULL DEFAULT 'EM_CURSO',
  quantidade    INT UNSIGNED NULL,
  observacoes   VARCHAR(300) NULL,
  CONSTRAINT pk_execucao PRIMARY KEY (id_execucao),
  CONSTRAINT uq_execucao_lote UNIQUE (codigo_lote),
  CONSTRAINT fk_execucao_atribuicao FOREIGN KEY (id_atribuicao) REFERENCES atribuicao (id_atribuicao),
  CONSTRAINT fk_execucao_operador FOREIGN KEY (id_operador) REFERENCES utilizador (id_utilizador),
  CONSTRAINT ck_rn13_fim_consistente CHECK
    ((estado = 'EM_CURSO' AND fim IS NULL) OR (estado <> 'EM_CURSO' AND fim IS NOT NULL)),
  CONSTRAINT ck_execucao_datas CHECK (fim IS NULL OR fim >= inicio),
  CONSTRAINT ck_execucao_quantidade CHECK (estado <> 'CONCLUIDA' OR quantidade IS NOT NULL)
) ENGINE=InnoDB;

-- Registo de quem fez o quê e quando. Só se insere (RN15).
-- É a aplicação que escreve nesta tabela. O autor é opcional, porque as
-- tentativas de início de sessão de utilizadores desconhecidos não têm autor.
CREATE TABLE auditoria (
  id_auditoria BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  quando       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  id_utilizador INT UNSIGNED NULL,
  acao         VARCHAR(30)  NOT NULL,
  entidade     VARCHAR(30)  NOT NULL,
  id_entidade  INT UNSIGNED NULL,
  detalhe      VARCHAR(500) NULL,
  CONSTRAINT pk_auditoria PRIMARY KEY (id_auditoria),
  CONSTRAINT fk_auditoria_utilizador FOREIGN KEY (id_utilizador) REFERENCES utilizador (id_utilizador)
) ENGINE=InnoDB;

CREATE INDEX idx_versao_estado ON versao_receita (estado);
CREATE INDEX idx_atribuicao_maquina ON atribuicao (id_maquina, data_fim);
CREATE INDEX idx_execucao_inicio ON execucao (inicio);
CREATE INDEX idx_auditoria_quando ON auditoria (quando);
CREATE INDEX idx_auditoria_entidade ON auditoria (entidade, id_entidade);

-- ---------------------------------------------------------------------
-- 3. Gatilhos
-- As restrições declarativas (PRIMARY KEY, UNIQUE, FOREIGN KEY e CHECK)
-- tratam do que se vê numa só linha. O que depende de outras tabelas ou
-- do estado anterior é tratado por gatilhos, que recusam a operação com
-- uma mensagem que começa pelo código da regra (por exemplo, RN04).
-- ---------------------------------------------------------------------
DELIMITER $$

-- versao_receita: nasce em rascunho e com número sequencial (RN01, RN03)
CREATE TRIGGER trg_versao_receita_bi BEFORE INSERT ON versao_receita
FOR EACH ROW
BEGIN
  SET NEW.estado = 'RASCUNHO';
  SET NEW.submetida_em = NULL;
  SET NEW.id_aprovador = NULL;
  SET NEW.decidida_em = NULL;
  SET NEW.comentario_decisao = NULL;
  SET NEW.obsoleta_em = NULL;
  SET NEW.motivo_obsolescencia = NULL;
  IF NEW.numero_versao IS NULL OR NEW.numero_versao = 0 THEN
    SET NEW.numero_versao = (SELECT COALESCE(MAX(numero_versao), 0) + 1
                               FROM versao_receita WHERE id_receita = NEW.id_receita);
  END IF;
END$$

-- versao_receita: transições permitidas (RN01), versão fixa fora do
-- rascunho (RN02), identidade que não muda (RN03), submeter exige
-- parâmetros (RN06)
CREATE TRIGGER trg_versao_receita_bu BEFORE UPDATE ON versao_receita
FOR EACH ROW
BEGIN
  DECLARE v_n INT DEFAULT 0;
  IF NOT (NEW.id_receita <=> OLD.id_receita AND NEW.numero_versao <=> OLD.numero_versao
          AND NEW.id_criador <=> OLD.id_criador AND NEW.criada_em <=> OLD.criada_em) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN03: a receita, o número e o criador da versão não se alteram.';
  END IF;
  IF OLD.estado IN ('APROVADA','REJEITADA','OBSOLETA')
     AND NOT (NEW.id_aprovador <=> OLD.id_aprovador AND NEW.decidida_em <=> OLD.decidida_em
              AND NEW.comentario_decisao <=> OLD.comentario_decisao) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN02: a decisão sobre uma versão não se altera.';
  END IF;
  IF OLD.estado = NEW.estado THEN
    IF OLD.estado <> 'RASCUNHO'
       AND NOT (NEW.notas <=> OLD.notas AND NEW.submetida_em <=> OLD.submetida_em
                AND NEW.obsoleta_em <=> OLD.obsoleta_em
                AND NEW.motivo_obsolescencia <=> OLD.motivo_obsolescencia) THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'RN02: só as versões em rascunho se alteram.';
    END IF;
  ELSE
    IF NOT ((OLD.estado = 'RASCUNHO' AND NEW.estado = 'EM_REVISAO')
         OR (OLD.estado = 'EM_REVISAO' AND NEW.estado IN ('APROVADA','REJEITADA'))
         OR (OLD.estado = 'APROVADA' AND NEW.estado = 'OBSOLETA')) THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'RN01: a transição de estado da versão não é permitida.';
    END IF;
    IF NEW.estado = 'EM_REVISAO' THEN
      SELECT COUNT(*) INTO v_n FROM versao_parametro WHERE id_versao = OLD.id_versao;
      IF v_n = 0 THEN
        SIGNAL SQLSTATE '45000'
          SET MESSAGE_TEXT = 'RN06: a versão precisa de pelo menos um parâmetro para ser submetida.';
      END IF;
      SET NEW.submetida_em = COALESCE(NEW.submetida_em, NOW());
    ELSEIF NEW.estado IN ('APROVADA','REJEITADA') THEN
      SET NEW.decidida_em = COALESCE(NEW.decidida_em, NOW());
    ELSE
      SET NEW.obsoleta_em = COALESCE(NEW.obsoleta_em, NOW());
    END IF;
  END IF;
END$$

-- versao_receita: ao obsoletar, terminam as atribuições em aberto (RN11)
CREATE TRIGGER trg_versao_receita_au AFTER UPDATE ON versao_receita
FOR EACH ROW
BEGIN
  IF NEW.estado = 'OBSOLETA' AND OLD.estado <> 'OBSOLETA' THEN
    UPDATE atribuicao
       SET data_fim = GREATEST(NEW.obsoleta_em, data_inicio)
     WHERE id_versao = NEW.id_versao AND data_fim IS NULL;
  END IF;
END$$

-- versao_parametro: só em rascunho (RN02), parâmetro ativo (RN16),
-- limites absolutos (RN07)
CREATE TRIGGER trg_versao_parametro_bi BEFORE INSERT ON versao_parametro
FOR EACH ROW
BEGIN
  DECLARE v_estado VARCHAR(20);
  DECLARE v_min DECIMAL(12,3);
  DECLARE v_max DECIMAL(12,3);
  DECLARE v_ativo BOOLEAN;
  SELECT estado INTO v_estado FROM versao_receita WHERE id_versao = NEW.id_versao;
  IF v_estado <> 'RASCUNHO' THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN02: só se alteram parâmetros de versões em rascunho.';
  END IF;
  SELECT limite_abs_min, limite_abs_max, ativo INTO v_min, v_max, v_ativo
    FROM parametro WHERE id_parametro = NEW.id_parametro;
  IF NOT v_ativo THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN16: o parâmetro está desativado.';
  END IF;
  IF (v_min IS NOT NULL AND NEW.valor_min < v_min) OR (v_max IS NOT NULL AND NEW.valor_max > v_max) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN07: valores fora dos limites absolutos do parâmetro.';
  END IF;
END$$

CREATE TRIGGER trg_versao_parametro_bu BEFORE UPDATE ON versao_parametro
FOR EACH ROW
BEGIN
  DECLARE v_estado VARCHAR(20);
  DECLARE v_min DECIMAL(12,3);
  DECLARE v_max DECIMAL(12,3);
  SELECT estado INTO v_estado FROM versao_receita WHERE id_versao = OLD.id_versao;
  IF v_estado <> 'RASCUNHO' THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN02: só se alteram parâmetros de versões em rascunho.';
  END IF;
  IF NOT (NEW.id_versao <=> OLD.id_versao AND NEW.id_parametro <=> OLD.id_parametro) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN08: a linha de parâmetro não muda de versão nem de parâmetro.';
  END IF;
  SELECT limite_abs_min, limite_abs_max INTO v_min, v_max
    FROM parametro WHERE id_parametro = NEW.id_parametro;
  IF (v_min IS NOT NULL AND NEW.valor_min < v_min) OR (v_max IS NOT NULL AND NEW.valor_max > v_max) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN07: valores fora dos limites absolutos do parâmetro.';
  END IF;
END$$

CREATE TRIGGER trg_versao_parametro_bd BEFORE DELETE ON versao_parametro
FOR EACH ROW
BEGIN
  DECLARE v_estado VARCHAR(20);
  SELECT estado INTO v_estado FROM versao_receita WHERE id_versao = OLD.id_versao;
  IF v_estado <> 'RASCUNHO' THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN02: só se alteram parâmetros de versões em rascunho.';
  END IF;
END$$

-- atribuicao: só versões aprovadas e máquinas ativas (RN09); uma atribuição
-- em aberto por máquina e receita (RN10)
CREATE TRIGGER trg_atribuicao_bi BEFORE INSERT ON atribuicao
FOR EACH ROW
BEGIN
  DECLARE v_estado_versao VARCHAR(20);
  DECLARE v_id_receita INT UNSIGNED;
  DECLARE v_estado_maquina VARCHAR(20);
  DECLARE v_n INT DEFAULT 0;
  SELECT estado, id_receita INTO v_estado_versao, v_id_receita
    FROM versao_receita WHERE id_versao = NEW.id_versao;
  IF v_estado_versao <> 'APROVADA' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN09: só se atribuem versões aprovadas.';
  END IF;
  SELECT estado INTO v_estado_maquina FROM maquina WHERE id_maquina = NEW.id_maquina;
  IF v_estado_maquina <> 'ATIVA' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN09: só se atribuem versões a máquinas ativas.';
  END IF;
  IF NEW.data_fim IS NULL THEN
    SELECT COUNT(*) INTO v_n
      FROM atribuicao a JOIN versao_receita v ON v.id_versao = a.id_versao
     WHERE a.id_maquina = NEW.id_maquina AND a.data_fim IS NULL AND v.id_receita = v_id_receita;
    IF v_n > 0 THEN
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'RN10: a máquina já tem uma atribuição em aberto desta receita.';
    END IF;
  END IF;
END$$

-- atribuicao: depois de criada, só se pode terminar (RN11)
CREATE TRIGGER trg_atribuicao_bu BEFORE UPDATE ON atribuicao
FOR EACH ROW
BEGIN
  IF NOT (NEW.id_maquina <=> OLD.id_maquina AND NEW.id_versao <=> OLD.id_versao
          AND NEW.id_atribuidor <=> OLD.id_atribuidor AND NEW.data_inicio <=> OLD.data_inicio)
     OR (OLD.data_fim IS NOT NULL AND NOT (NEW.data_fim <=> OLD.data_fim)) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN11: uma atribuição só se pode terminar, não se altera.';
  END IF;
END$$

-- execucao: começa sempre em curso, com atribuição vigente de uma versão
-- aprovada, numa máquina ativa e sem outro lote em curso (RN12)
CREATE TRIGGER trg_execucao_bi BEFORE INSERT ON execucao
FOR EACH ROW
BEGIN
  DECLARE v_inicio DATETIME;
  DECLARE v_fim DATETIME;
  DECLARE v_estado_versao VARCHAR(20);
  DECLARE v_estado_maquina VARCHAR(20);
  DECLARE v_id_maquina INT UNSIGNED;
  DECLARE v_n INT DEFAULT 0;
  SET NEW.estado = 'EM_CURSO';
  SET NEW.fim = NULL;
  SET NEW.quantidade = NULL;
  IF NEW.inicio IS NULL THEN
    SET NEW.inicio = NOW();
  END IF;
  SELECT a.data_inicio, a.data_fim, v.estado, m.estado, a.id_maquina
    INTO v_inicio, v_fim, v_estado_versao, v_estado_maquina, v_id_maquina
    FROM atribuicao a
    JOIN versao_receita v ON v.id_versao = a.id_versao
    JOIN maquina m ON m.id_maquina = a.id_maquina
   WHERE a.id_atribuicao = NEW.id_atribuicao;
  IF v_estado_versao <> 'APROVADA'
     OR v_inicio > NEW.inicio OR (v_fim IS NOT NULL AND v_fim <= NEW.inicio) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN12: a execução exige uma atribuição vigente de uma versão aprovada.';
  END IF;
  IF v_estado_maquina <> 'ATIVA' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN12: a máquina não está ativa.';
  END IF;
  SELECT COUNT(*) INTO v_n
    FROM execucao e JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao
   WHERE e.estado = 'EM_CURSO' AND a.id_maquina = v_id_maquina;
  IF v_n > 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN12: a máquina já tem um lote em curso.';
  END IF;
END$$

-- execucao: depois de terminada não se altera (RN13)
CREATE TRIGGER trg_execucao_bu BEFORE UPDATE ON execucao
FOR EACH ROW
BEGIN
  IF OLD.estado <> 'EM_CURSO' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN13: uma execução terminada não se altera.';
  END IF;
  IF NOT (NEW.id_atribuicao <=> OLD.id_atribuicao AND NEW.codigo_lote <=> OLD.codigo_lote
          AND NEW.id_operador <=> OLD.id_operador AND NEW.inicio <=> OLD.inicio) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'RN13: o lote, a atribuição e o operador de uma execução não se alteram.';
  END IF;
  IF NEW.estado <> 'EM_CURSO' AND NEW.fim IS NULL THEN
    SET NEW.fim = NOW();
  END IF;
END$$

-- auditoria: só se insere (RN15)
CREATE TRIGGER trg_auditoria_bu BEFORE UPDATE ON auditoria
FOR EACH ROW
BEGIN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN15: os registos de auditoria não se alteram.';
END$$

CREATE TRIGGER trg_auditoria_bd BEFORE DELETE ON auditoria
FOR EACH ROW
BEGIN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RN15: os registos de auditoria não se apagam.';
END$$

DELIMITER ;

-- ---------------------------------------------------------------------
-- 4. Vistas
-- ---------------------------------------------------------------------

-- Parâmetros de cada versão, com nominal, mínimo e máximo (UC11, UC13)
CREATE VIEW vw_parametros_versao AS
SELECT v.id_versao, r.codigo AS receita, v.numero_versao,
       p.id_parametro, p.nome AS parametro, p.unidade,
       vp.valor_nominal, vp.valor_min, vp.valor_max
  FROM versao_parametro vp
  JOIN versao_receita v ON v.id_versao = vp.id_versao
  JOIN receita r ON r.id_receita = v.id_receita
  JOIN parametro p ON p.id_parametro = vp.id_parametro;

-- Receita e versão vigentes em cada máquina (UC11): a atribuição já começou
-- e ainda não terminou
CREATE VIEW vw_receitas_vigentes AS
SELECT m.id_maquina, m.codigo AS maquina, m.designacao AS maquina_designacao,
       m.estado AS estado_maquina,
       a.id_atribuicao, a.data_inicio,
       r.id_receita, r.codigo AS receita, r.nome AS receita_nome, r.produto,
       v.id_versao, v.numero_versao
  FROM atribuicao a
  JOIN maquina m ON m.id_maquina = a.id_maquina
  JOIN versao_receita v ON v.id_versao = a.id_versao
  JOIN receita r ON r.id_receita = v.id_receita
 WHERE a.data_inicio <= NOW() AND (a.data_fim IS NULL OR a.data_fim > NOW());

-- Rastreabilidade de cada lote (UC14): máquina, versão usada, operador,
-- aprovador e os parâmetros com os limites em vigor
CREATE VIEW vw_rastreabilidade_lote AS
SELECT e.codigo_lote, e.estado AS estado_execucao, e.inicio, e.fim,
       e.quantidade, e.observacoes,
       m.codigo AS maquina, r.codigo AS receita, r.nome AS receita_nome,
       v.id_versao, v.numero_versao,
       uo.nome AS operador, ua.nome AS aprovador, v.decidida_em AS aprovada_em,
       p.nome AS parametro, p.unidade, vp.valor_nominal, vp.valor_min, vp.valor_max
  FROM execucao e
  JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao
  JOIN maquina m ON m.id_maquina = a.id_maquina
  JOIN versao_receita v ON v.id_versao = a.id_versao
  JOIN receita r ON r.id_receita = v.id_receita
  JOIN utilizador uo ON uo.id_utilizador = e.id_operador
  LEFT JOIN utilizador ua ON ua.id_utilizador = v.id_aprovador
  LEFT JOIN versao_parametro vp ON vp.id_versao = v.id_versao
  LEFT JOIN parametro p ON p.id_parametro = vp.id_parametro;

-- ---------------------------------------------------------------------
-- 5. Dados de exemplo
-- Seguem o ciclo de vida real (rascunho, revisão, decisão, atribuição,
-- execução), por isso passam por todos os gatilhos.
-- Palavra-passe de todas as contas de demonstração: GesRec2026!
-- ---------------------------------------------------------------------

INSERT INTO utilizador (id_utilizador, nome, username, email, password_hash, perfil, criado_em) VALUES
 (1, 'Marta Oliveira', 'admin',    'marta.oliveira@fabrica.example',
  '$2b$12$lbvL0CbP3PCIS4PZSaCnAOJkfy7.2AmcRYuM7YsdM6bn1H.Ho6roC', 'ADMIN',     '2026-08-15 09:00:00'),
 (2, 'Rui Moreira',    'rmoreira', 'rui.moreira@fabrica.example',
  '$2b$12$yZBj4QeKF/O2694NqsKDWOAHbrAbE2jlnBjoN.5BeDYSqcz5imQJi', 'TECNICO',   '2026-08-15 09:05:00'),
 (3, 'Sofia Almeida',  'salmeida', 'sofia.almeida@fabrica.example',
  '$2b$12$gEKl1eBjb5380SNLJxGY8OtZSqmLwF4DoNAhYEduHVoeSDIdopok6', 'TECNICO',   '2026-08-15 09:06:00'),
 (4, 'Carlos Pinto',   'cpinto',   'carlos.pinto@fabrica.example',
  '$2b$12$ErgRT96fiElJvusn0R4uEOtVlPxz/nNAVHaIB9hi1uIKEJB5PsWdm', 'APROVADOR', '2026-08-15 09:10:00'),
 (5, 'Tiago Costa',    'tcosta',   'tiago.costa@fabrica.example',
  '$2b$12$4s.zMpkac3PCACaKqfXKyeMNLRJQw3C0AUpPunUY/QFY0UwJllQsO', 'OPERADOR',  '2026-08-15 09:15:00'),
 (6, 'Inês Rocha',     'irocha',   'ines.rocha@fabrica.example',
  '$2b$12$I0/9zEAezl.OKQ3Yeb1OsOkeJa1GOm7foq1uHTWpNKGAj4lGkrX6u', 'OPERADOR',  '2026-08-15 09:16:00');

INSERT INTO maquina (id_maquina, codigo, designacao, tipo, localizacao, estado) VALUES
 (1, 'INJ-01', 'Injetora 1 (150 t)',   'Injeção de plástico', 'Pavilhão A, linha 1', 'ATIVA'),
 (2, 'INJ-02', 'Injetora 2 (200 t)',   'Injeção de plástico', 'Pavilhão A, linha 2', 'ATIVA'),
 (3, 'EST-01', 'Estufa de cura 1',     'Estufa',              'Pavilhão B',          'ATIVA'),
 (4, 'EXT-01', 'Extrusora 1',          'Extrusão',            'Pavilhão C',          'EM_MANUTENCAO'),
 (5, 'INJ-05', 'Injetora 5 (80 t)',    'Injeção de plástico', 'Pavilhão A, linha 5', 'ATIVA');

INSERT INTO parametro (id_parametro, nome, unidade, limite_abs_min, limite_abs_max) VALUES
 (1, 'Temperatura do cilindro',  '°C',   150,   300),
 (2, 'Pressão de injeção',       'bar',  100,  1800),
 (3, 'Velocidade de injeção',    'mm/s',   5,   200),
 (4, 'Tempo de arrefecimento',   's',      1,   120),
 (5, 'Pressão de compactação',   'bar',    0,  1200),
 (6, 'Temperatura do molde',     '°C',    10,   120),
 (7, 'Tempo de ciclo',           's',      5,   180),
 (8, 'Temperatura da estufa',    '°C',    40,   250),
 (9, 'Tempo de cura',            'min',    5,   480);

INSERT INTO receita (id_receita, codigo, nome, produto, descricao, criada_em) VALUES
 (1, 'REC-001', 'Tampa PP 45 mm',        'Tampa de polipropileno 45 mm', 'Injeção da tampa de 45 mm.',        '2026-08-20 09:30:00'),
 (2, 'REC-002', 'Caixa ABS 120x80',      'Caixa técnica em ABS 120x80',  'Injeção da caixa técnica.',         '2026-10-10 09:00:00'),
 (3, 'REC-003', 'Cura de resina epóxi',  'Peça em resina epóxi',         'Ciclo de cura na estufa.',          '2026-10-05 09:00:00');

-- REC-001, versão 1: criada, submetida e aprovada
INSERT INTO versao_receita (id_versao, id_receita, id_criador, notas, criada_em) VALUES
 (1, 1, 2, 'Primeira versão, com os valores usados no arranque da máquina.', '2026-08-20 10:00:00');
INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES
 (1, 1, 220,  215,  225), (1, 2, 950, 900, 1000), (1, 3, 60, 55, 65),
 (1, 4, 18, 16, 20),      (1, 5, 450, 420, 480),  (1, 6, 40, 35, 45);
UPDATE versao_receita SET estado = 'EM_REVISAO', submetida_em = '2026-08-21 09:00:00' WHERE id_versao = 1;
UPDATE versao_receita SET estado = 'APROVADA', id_aprovador = 4, decidida_em = '2026-08-22 11:30:00' WHERE id_versao = 1;

-- A versão 1 é atribuída à INJ-01 e à INJ-02
INSERT INTO atribuicao (id_atribuicao, id_maquina, id_versao, id_atribuidor, data_inicio) VALUES
 (1, 1, 1, 2, '2026-09-01 08:00:00'),
 (2, 2, 1, 3, '2026-09-15 08:00:00');

-- Dois lotes com a versão 1
INSERT INTO execucao (id_execucao, codigo_lote, id_atribuicao, id_operador, inicio) VALUES
 (1, 'L2609-001', 1, 5, '2026-09-02 08:10:00'),
 (2, 'L2609-002', 2, 6, '2026-09-16 08:00:00');
UPDATE execucao SET estado = 'CONCLUIDA', fim = '2026-09-02 16:05:00', quantidade = 4200 WHERE id_execucao = 1;
UPDATE execucao SET estado = 'CONCLUIDA', fim = '2026-09-16 15:45:00', quantidade = 3900 WHERE id_execucao = 2;

-- REC-001, versão 2: parte da versão 1 (ajustes e tempo de ciclo acrescentado)
INSERT INTO versao_receita (id_versao, id_receita, id_criador, notas, criada_em) VALUES
 (2, 1, 3, 'Ajuste da temperatura e da pressão para reduzir falhas de enchimento; acrescentado o tempo de ciclo.', '2026-09-28 14:00:00');
INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES
 (2, 1, 225,  220,  230), (2, 2, 980, 930, 1030), (2, 3, 60, 55, 65),
 (2, 4, 20, 18, 22),      (2, 5, 470, 440, 500),  (2, 6, 40, 35, 45),
 (2, 7, 38, 35, 41);
UPDATE versao_receita SET estado = 'EM_REVISAO', submetida_em = '2026-09-29 10:00:00' WHERE id_versao = 2;
UPDATE versao_receita SET estado = 'APROVADA', id_aprovador = 4, decidida_em = '2026-10-05 15:00:00' WHERE id_versao = 2;

-- A INJ-01 passa para a versão 2; a versão 1 fica obsoleta e, por isso, a
-- atribuição da INJ-02 termina sozinha (RN11)
UPDATE atribuicao SET data_fim = '2026-10-06 07:30:00' WHERE id_atribuicao = 1;
INSERT INTO atribuicao (id_atribuicao, id_maquina, id_versao, id_atribuidor, data_inicio) VALUES
 (3, 1, 2, 2, '2026-10-06 07:30:00');
UPDATE versao_receita SET estado = 'OBSOLETA', obsoleta_em = '2026-10-06 09:00:00',
       motivo_obsolescencia = 'Substituída pela versão 2.' WHERE id_versao = 1;
INSERT INTO atribuicao (id_atribuicao, id_maquina, id_versao, id_atribuidor, data_inicio) VALUES
 (4, 2, 2, 2, '2026-10-06 09:05:00');

INSERT INTO execucao (id_execucao, codigo_lote, id_atribuicao, id_operador, inicio) VALUES
 (3, 'L2610-001', 3, 5, '2026-10-07 08:00:00'),
 (4, 'L2610-002', 4, 6, '2026-10-08 06:00:00');
UPDATE execucao SET estado = 'CONCLUIDA', fim = '2026-10-07 15:50:00', quantidade = 4500 WHERE id_execucao = 3;
UPDATE execucao SET estado = 'INTERROMPIDA', fim = '2026-10-08 09:40:00', quantidade = 1100,
       observacoes = 'Interrompido por falta de matéria-prima.' WHERE id_execucao = 4;

-- REC-002: versão 1 aprovada e atribuída; versão 2 rejeitada
INSERT INTO versao_receita (id_versao, id_receita, id_criador, notas, criada_em) VALUES
 (4, 2, 2, 'Primeira versão da caixa ABS.', '2026-10-10 10:00:00');
INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES
 (4, 1, 235, 230, 240), (4, 2, 1100, 1050, 1150), (4, 3, 45, 40, 50),
 (4, 4, 25, 23, 27),    (4, 5, 520, 490, 550),    (4, 6, 60, 55, 65);
UPDATE versao_receita SET estado = 'EM_REVISAO', submetida_em = '2026-10-12 09:00:00' WHERE id_versao = 4;
UPDATE versao_receita SET estado = 'APROVADA', id_aprovador = 4, decidida_em = '2026-10-15 10:00:00' WHERE id_versao = 4;
INSERT INTO atribuicao (id_atribuicao, id_maquina, id_versao, id_atribuidor, data_inicio) VALUES
 (5, 2, 4, 3, '2026-10-20 08:00:00');
INSERT INTO execucao (id_execucao, codigo_lote, id_atribuicao, id_operador, inicio) VALUES
 (5, 'L2611-001', 5, 5, '2026-11-03 08:00:00');
UPDATE execucao SET estado = 'CONCLUIDA', fim = '2026-11-03 16:00:00', quantidade = 2800 WHERE id_execucao = 5;

INSERT INTO versao_receita (id_versao, id_receita, id_criador, notas, criada_em) VALUES
 (5, 2, 3, 'Aumento da temperatura do cilindro para melhorar o acabamento.', '2026-11-10 11:00:00');
INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES
 (5, 1, 245, 240, 250), (5, 2, 1100, 1050, 1150), (5, 3, 45, 40, 50),
 (5, 4, 25, 23, 27),    (5, 5, 520, 490, 550),    (5, 6, 60, 55, 65);
UPDATE versao_receita SET estado = 'EM_REVISAO', submetida_em = '2026-11-11 09:00:00' WHERE id_versao = 5;
UPDATE versao_receita SET estado = 'REJEITADA', id_aprovador = 4, decidida_em = '2026-11-12 10:20:00',
       comentario_decisao = 'Temperatura do cilindro acima do limite recomendado pelo fornecedor da matéria-prima.'
 WHERE id_versao = 5;

-- REC-003: versão 1 aprovada e atribuída à estufa; versão 2 em rascunho
INSERT INTO versao_receita (id_versao, id_receita, id_criador, notas, criada_em) VALUES
 (6, 3, 3, 'Primeira versão do ciclo de cura.', '2026-10-05 10:00:00');
INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES
 (6, 8, 120, 115, 125), (6, 9, 90, 85, 95);
UPDATE versao_receita SET estado = 'EM_REVISAO', submetida_em = '2026-10-07 09:00:00' WHERE id_versao = 6;
UPDATE versao_receita SET estado = 'APROVADA', id_aprovador = 4, decidida_em = '2026-10-09 10:00:00' WHERE id_versao = 6;
INSERT INTO atribuicao (id_atribuicao, id_maquina, id_versao, id_atribuidor, data_inicio) VALUES
 (6, 3, 6, 2, '2026-10-12 08:00:00');
INSERT INTO execucao (id_execucao, codigo_lote, id_atribuicao, id_operador, inicio) VALUES
 (6, 'L2611-002', 6, 6, '2026-11-05 07:30:00');
UPDATE execucao SET estado = 'CONCLUIDA', fim = '2026-11-05 15:30:00', quantidade = 300 WHERE id_execucao = 6;

INSERT INTO versao_receita (id_versao, id_receita, id_criador, notas, criada_em) VALUES
 (7, 3, 3, 'Cura um pouco mais quente e mais curta.', '2026-12-01 10:00:00');
INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES
 (7, 8, 125, 120, 130), (7, 9, 80, 75, 85);

-- REC-001, versão 3: submetida e à espera de decisão
INSERT INTO versao_receita (id_versao, id_receita, id_criador, notas, criada_em) VALUES
 (3, 1, 2, 'Aumento da pressão de injeção para reduzir rechupes; o tempo de ciclo sai da receita.', '2026-11-24 09:30:00');
INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES
 (3, 1, 225, 220, 230), (3, 2, 1000, 950, 1050), (3, 3, 60, 55, 65),
 (3, 4, 21, 19, 23),    (3, 5, 470, 440, 500),   (3, 6, 40, 35, 45);
UPDATE versao_receita SET estado = 'EM_REVISAO', submetida_em = '2026-11-25 08:45:00' WHERE id_versao = 3;

-- Um lote em curso na INJ-01
INSERT INTO execucao (id_execucao, codigo_lote, id_atribuicao, id_operador, inicio) VALUES
 (7, 'L2612-001', 3, 5, '2026-12-11 14:00:00');

-- Registo de auditoria que a aplicação teria escrito
INSERT INTO auditoria (quando, id_utilizador, acao, entidade, id_entidade, detalhe) VALUES
 ('2026-08-15 09:05:00', 1, 'CRIAR',            'UTILIZADOR', 2, 'Conta rmoreira (TECNICO)'),
 ('2026-08-15 09:10:00', 1, 'CRIAR',            'UTILIZADOR', 4, 'Conta cpinto (APROVADOR)'),
 ('2026-08-20 10:00:00', 2, 'CRIAR_VERSAO',     'VERSAO',     1, 'REC-001 v1'),
 ('2026-08-21 09:00:00', 2, 'SUBMETER',         'VERSAO',     1, 'REC-001 v1'),
 ('2026-08-22 11:30:00', 4, 'APROVAR',          'VERSAO',     1, 'REC-001 v1'),
 ('2026-09-01 07:55:00', 2, 'ATRIBUIR',         'ATRIBUICAO', 1, 'REC-001 v1 a INJ-01'),
 ('2026-09-02 08:10:00', 5, 'INICIAR_LOTE',     'EXECUCAO',   1, 'L2609-001 em INJ-01'),
 ('2026-09-02 16:05:00', 5, 'CONCLUIR_LOTE',    'EXECUCAO',   1, 'L2609-001: 4200 peças'),
 ('2026-09-15 07:50:00', 3, 'ATRIBUIR',         'ATRIBUICAO', 2, 'REC-001 v1 a INJ-02'),
 ('2026-09-16 08:00:00', 6, 'INICIAR_LOTE',     'EXECUCAO',   2, 'L2609-002 em INJ-02'),
 ('2026-09-16 15:45:00', 6, 'CONCLUIR_LOTE',    'EXECUCAO',   2, 'L2609-002: 3900 peças'),
 ('2026-09-28 14:00:00', 3, 'CRIAR_VERSAO',     'VERSAO',     2, 'REC-001 v2, a partir da v1'),
 ('2026-09-29 10:00:00', 3, 'SUBMETER',         'VERSAO',     2, 'REC-001 v2'),
 ('2026-10-05 15:00:00', 4, 'APROVAR',          'VERSAO',     2, 'REC-001 v2'),
 ('2026-10-06 07:30:00', 2, 'REVOGAR',          'ATRIBUICAO', 1, 'REC-001 v1 retirada de INJ-01'),
 ('2026-10-06 07:30:00', 2, 'ATRIBUIR',         'ATRIBUICAO', 3, 'REC-001 v2 a INJ-01'),
 ('2026-10-06 09:00:00', 4, 'OBSOLETAR',        'VERSAO',     1, 'REC-001 v1: substituída pela versão 2.'),
 ('2026-10-06 09:05:00', 2, 'ATRIBUIR',         'ATRIBUICAO', 4, 'REC-001 v2 a INJ-02'),
 ('2026-10-07 08:00:00', 5, 'INICIAR_LOTE',     'EXECUCAO',   3, 'L2610-001 em INJ-01'),
 ('2026-10-07 15:50:00', 5, 'CONCLUIR_LOTE',    'EXECUCAO',   3, 'L2610-001: 4500 peças'),
 ('2026-10-08 06:00:00', 6, 'INICIAR_LOTE',     'EXECUCAO',   4, 'L2610-002 em INJ-02'),
 ('2026-10-08 09:40:00', 6, 'INTERROMPER_LOTE', 'EXECUCAO',   4, 'L2610-002: falta de matéria-prima'),
 ('2026-10-15 10:00:00', 4, 'APROVAR',          'VERSAO',     4, 'REC-002 v1'),
 ('2026-11-02 08:01:00', NULL, 'LOGIN_FALHADO', 'UTILIZADOR', NULL, 'Utilizador desconhecido: jsilva'),
 ('2026-11-10 11:00:00', 3, 'CRIAR_VERSAO',     'VERSAO',     5, 'REC-002 v2, a partir da v1'),
 ('2026-11-11 09:00:00', 3, 'SUBMETER',         'VERSAO',     5, 'REC-002 v2'),
 ('2026-11-12 10:20:00', 4, 'REJEITAR',         'VERSAO',     5, 'REC-002 v2: temperatura acima do limite recomendado'),
 ('2026-11-24 09:30:00', 2, 'CRIAR_VERSAO',     'VERSAO',     3, 'REC-001 v3, a partir da v2'),
 ('2026-11-25 08:45:00', 2, 'SUBMETER',         'VERSAO',     3, 'REC-001 v3'),
 ('2026-12-11 14:00:00', 5, 'INICIAR_LOTE',     'EXECUCAO',   7, 'L2612-001 em INJ-01');

-- ---------------------------------------------------------------------
-- 6. Conta da aplicação, com privilégios mínimos (RS09)
-- A aplicação não pode criar, alterar nem apagar tabelas, nem apagar
-- dados que tenham histórico. A palavra-passe é só para demonstração:
-- numa instalação real deve ser trocada.
-- ---------------------------------------------------------------------
CREATE USER IF NOT EXISTS 'gesrec_app'@'localhost' IDENTIFIED BY 'Gesrec_App_2026';
CREATE USER IF NOT EXISTS 'gesrec_app'@'%' IDENTIFIED BY 'Gesrec_App_2026';
GRANT SELECT, INSERT, UPDATE ON gesrec.utilizador     TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON gesrec.utilizador     TO 'gesrec_app'@'%';
GRANT SELECT, INSERT, UPDATE ON gesrec.maquina        TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON gesrec.maquina        TO 'gesrec_app'@'%';
GRANT SELECT, INSERT, UPDATE ON gesrec.parametro      TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON gesrec.parametro      TO 'gesrec_app'@'%';
GRANT SELECT, INSERT, UPDATE ON gesrec.receita        TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON gesrec.receita        TO 'gesrec_app'@'%';
GRANT SELECT, INSERT, UPDATE ON gesrec.versao_receita TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON gesrec.versao_receita TO 'gesrec_app'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE ON gesrec.versao_parametro TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON gesrec.versao_parametro TO 'gesrec_app'@'%';
GRANT SELECT, INSERT, UPDATE ON gesrec.atribuicao     TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON gesrec.atribuicao     TO 'gesrec_app'@'%';
GRANT SELECT, INSERT, UPDATE ON gesrec.execucao       TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON gesrec.execucao       TO 'gesrec_app'@'%';
GRANT SELECT, INSERT         ON gesrec.auditoria      TO 'gesrec_app'@'localhost';
GRANT SELECT, INSERT         ON gesrec.auditoria      TO 'gesrec_app'@'%';
GRANT SELECT ON gesrec.vw_parametros_versao      TO 'gesrec_app'@'localhost';
GRANT SELECT ON gesrec.vw_parametros_versao      TO 'gesrec_app'@'%';
GRANT SELECT ON gesrec.vw_receitas_vigentes      TO 'gesrec_app'@'localhost';
GRANT SELECT ON gesrec.vw_receitas_vigentes      TO 'gesrec_app'@'%';
GRANT SELECT ON gesrec.vw_rastreabilidade_lote   TO 'gesrec_app'@'localhost';
GRANT SELECT ON gesrec.vw_rastreabilidade_lote   TO 'gesrec_app'@'%';

-- ---------------------------------------------------------------------
-- 7. Consultas de demonstração
-- ---------------------------------------------------------------------

-- Q1 (UC11): receitas vigentes em cada máquina
SELECT maquina, receita, receita_nome, numero_versao, data_inicio
  FROM vw_receitas_vigentes
 ORDER BY maquina, receita;

-- Q2 (UC11): parâmetros da receita vigente na máquina INJ-01
SELECT vp.parametro, vp.unidade, vp.valor_nominal, vp.valor_min, vp.valor_max
  FROM vw_receitas_vigentes rv
  JOIN vw_parametros_versao vp ON vp.id_versao = rv.id_versao
 WHERE rv.maquina = 'INJ-01'
 ORDER BY vp.parametro;

-- Q3 (UC05): histórico das versões da receita REC-001, com criador e aprovador
SELECT v.numero_versao, v.estado, uc.nome AS criador, ua.nome AS aprovador,
       v.criada_em, v.decidida_em
  FROM versao_receita v
  JOIN receita r ON r.id_receita = v.id_receita
  JOIN utilizador uc ON uc.id_utilizador = v.id_criador
  LEFT JOIN utilizador ua ON ua.id_utilizador = v.id_aprovador
 WHERE r.codigo = 'REC-001'
 ORDER BY v.numero_versao;

-- Q4 (UC13): diferenças entre as versões 1 e 2 da REC-001
WITH v1 AS (SELECT * FROM vw_parametros_versao WHERE receita = 'REC-001' AND numero_versao = 1),
     v2 AS (SELECT * FROM vw_parametros_versao WHERE receita = 'REC-001' AND numero_versao = 2)
SELECT v1.parametro, v1.valor_nominal AS nominal_v1, v2.valor_nominal AS nominal_v2,
       CASE WHEN v2.id_parametro IS NULL THEN 'retirado'
            WHEN v1.valor_nominal <> v2.valor_nominal OR v1.valor_min <> v2.valor_min
                 OR v1.valor_max <> v2.valor_max THEN 'alterado'
            ELSE 'igual' END AS diferenca
  FROM v1 LEFT JOIN v2 ON v2.id_parametro = v1.id_parametro
UNION ALL
SELECT v2.parametro, NULL, v2.valor_nominal, 'acrescentado'
  FROM v2 LEFT JOIN v1 ON v1.id_parametro = v2.id_parametro
 WHERE v1.id_parametro IS NULL;

-- Q5 (UC14): rastreabilidade do lote L2610-001
SELECT codigo_lote, maquina, receita, numero_versao, operador, aprovador,
       parametro, unidade, valor_min, valor_nominal, valor_max
  FROM vw_rastreabilidade_lote
 WHERE codigo_lote = 'L2610-001'
 ORDER BY parametro;

-- Q6 (UC14): execuções e peças produzidas por receita e versão
SELECT r.codigo AS receita, v.numero_versao, COUNT(*) AS execucoes,
       COALESCE(SUM(e.quantidade), 0) AS pecas
  FROM execucao e
  JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao
  JOIN versao_receita v ON v.id_versao = a.id_versao
  JOIN receita r ON r.id_receita = v.id_receita
 GROUP BY r.codigo, v.numero_versao
 ORDER BY r.codigo, v.numero_versao;

-- Q7 (UC11): máquinas ativas sem receita vigente
SELECT m.codigo, m.designacao
  FROM maquina m
 WHERE m.estado = 'ATIVA'
   AND NOT EXISTS (SELECT 1 FROM vw_receitas_vigentes rv WHERE rv.id_maquina = m.id_maquina);

-- Q8 (UC14): auditoria das versões, por ordem cronológica
SELECT a.quando, u.nome AS utilizador, a.acao, a.detalhe
  FROM auditoria a
  LEFT JOIN utilizador u ON u.id_utilizador = a.id_utilizador
 WHERE a.entidade = 'VERSAO'
 ORDER BY a.quando, a.id_auditoria;

-- ---------------------------------------------------------------------
-- 8. Testes às regras de negócio
-- Estão em comentário. Tira-se o comentário a uma instrução de cada vez
-- e cada uma deve falhar com a mensagem da regra. No Workbench um erro
-- interrompe a execução do resto do ficheiro, por isso corre-se uma de
-- cada vez. Os mesmos casos, e mais alguns, estão em tests/test_bd_regras.py.
-- ---------------------------------------------------------------------

-- T1 (RN04): o criador da versão 3 da REC-001 tenta aprová-la
--   UPDATE versao_receita SET estado = 'APROVADA', id_aprovador = 2 WHERE id_versao = 3;
--   Esperado: Check constraint 'ck_rn04_criador_diferente_aprovador' is violated.

-- T2 (RN02): alterar um parâmetro de uma versão aprovada
--   UPDATE versao_parametro SET valor_nominal = 221 WHERE id_versao = 2 AND id_parametro = 1;
--   Esperado: RN02: só se alteram parâmetros de versões em rascunho.

-- T3 (RN09): atribuir uma versão que ainda não está aprovada
--   INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) VALUES (5, 3, 2);
--   Esperado: RN09: só se atribuem versões aprovadas.

-- T4 (RN10): atribuir outra vez a REC-001 à INJ-01
--   INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) VALUES (1, 2, 2);
--   Esperado: RN10: a máquina já tem uma atribuição em aberto desta receita.

-- T5 (RN12): iniciar uma execução com uma atribuição já terminada
--   INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) VALUES ('L-TESTE-1', 1, 5);
--   Esperado: RN12: a execução exige uma atribuição vigente de uma versão aprovada.

-- T6 (RN07): parâmetro fora dos limites absolutos (temperatura da estufa, máximo de 250 °C)
--   UPDATE versao_parametro SET valor_nominal = 255, valor_max = 260 WHERE id_versao = 7 AND id_parametro = 8;
--   Esperado: RN07: valores fora dos limites absolutos do parâmetro.

-- T7 (RN15): alterar um registo de auditoria
--   UPDATE auditoria SET detalhe = 'alterado' WHERE id_auditoria = 1;
--   Esperado: RN15: os registos de auditoria não se alteram.

-- T8 (RN13): alterar uma execução terminada
--   UPDATE execucao SET quantidade = 1 WHERE id_execucao = 1;
--   Esperado: RN13: uma execução terminada não se altera.
