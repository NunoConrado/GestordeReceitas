"""Testes à base de dados: estrutura, dados de exemplo, regras de negócio e consultas.

Cada teste corre numa transação que se desfaz no fim. A coluna «Regra» da secção de
testes do relatório corresponde aos códigos RNxx usados aqui.
"""
import re
from decimal import Decimal

import pytest

from conftest import RAIZ

SIGNAL = 1644  # erro devolvido pelos gatilhos (SIGNAL SQLSTATE '45000')
CHECK = 3819  # restrição CHECK violada
DUPLICADO = 1062
FK_PAI = 1451  # não se apaga uma linha que outra ainda usa


# ---------------------------------------------------------------- estrutura

def test_nove_tabelas_e_duas_ligacoes_nn(sql):
    tabelas = {l["TABLE_NAME"] for l in sql.todos(
        "SELECT TABLE_NAME FROM information_schema.TABLES "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'")}
    assert tabelas == {"utilizador", "maquina", "parametro", "receita", "versao_receita",
                       "versao_parametro", "atribuicao", "execucao", "auditoria"}
    # Uma ligação N:N tem duas chaves estrangeiras para duas tabelas diferentes.
    for tabela, pais in (("versao_parametro", {"versao_receita", "parametro"}),
                         ("atribuicao", {"maquina", "versao_receita"})):
        referidas = {l["REFERENCED_TABLE_NAME"] for l in sql.todos(
            "SELECT REFERENCED_TABLE_NAME FROM information_schema.KEY_COLUMN_USAGE "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s "
            "AND REFERENCED_TABLE_NAME IS NOT NULL", (tabela,))}
        assert pais <= referidas


def test_numero_de_gatilhos_vistas_e_restricoes(sql):
    assert sql.um("SELECT COUNT(*) AS n FROM information_schema.TRIGGERS "
                  "WHERE TRIGGER_SCHEMA = DATABASE()")["n"] == 12
    assert sql.um("SELECT COUNT(*) AS n FROM information_schema.VIEWS "
                  "WHERE TABLE_SCHEMA = DATABASE()")["n"] == 3
    assert sql.um("SELECT COUNT(*) AS n FROM information_schema.TABLE_CONSTRAINTS "
                  "WHERE TABLE_SCHEMA = DATABASE() AND CONSTRAINT_TYPE = 'CHECK'")["n"] >= 12


def test_motor_e_codificacao(sql):
    motores = {l["ENGINE"] for l in sql.todos(
        "SELECT ENGINE FROM information_schema.TABLES "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_TYPE = 'BASE TABLE'")}
    assert motores == {"InnoDB"}
    assert sql.um("SELECT @@character_set_database AS c")["c"] == "utf8mb4"


def test_dados_de_exemplo(sql):
    contagens = {
        "utilizador": 6, "maquina": 5, "parametro": 9, "receita": 3,
        "versao_receita": 7, "versao_parametro": 35, "atribuicao": 6, "execucao": 7,
    }
    for tabela, esperado in contagens.items():
        assert sql.um(f"SELECT COUNT(*) AS n FROM {tabela}")["n"] == esperado, tabela
    estados = {l["estado"] for l in sql.todos("SELECT DISTINCT estado FROM versao_receita")}
    assert estados == {"RASCUNHO", "EM_REVISAO", "APROVADA", "REJEITADA", "OBSOLETA"}


# ------------------------------------------------------------ regras de negócio

def test_rn04_criador_nao_aprova(sql):  # T1
    codigo, msg = sql.erro("UPDATE versao_receita SET estado='APROVADA', id_aprovador=2 "
                           "WHERE id_versao=3")
    assert codigo == CHECK and "ck_rn04_criador_diferente_aprovador" in msg


def test_rn02_nao_se_altera_parametro_de_versao_aprovada(sql):  # T2
    codigo, msg = sql.erro("UPDATE versao_parametro SET valor_nominal=221 "
                           "WHERE id_versao=2 AND id_parametro=1")
    assert codigo == SIGNAL and "RN02" in msg


@pytest.mark.parametrize("instrucao", [
    "INSERT INTO versao_parametro VALUES (2, 8, 100, 90, 110)",
    "DELETE FROM versao_parametro WHERE id_versao=2 AND id_parametro=1",
    "UPDATE versao_receita SET notas='mudei' WHERE id_versao=2",
    "UPDATE versao_parametro SET valor_nominal=1000 WHERE id_versao=3 AND id_parametro=2",
])
def test_rn02_versoes_fora_do_rascunho_ficam_fixas(sql, instrucao):
    codigo, msg = sql.erro(instrucao)
    assert codigo == SIGNAL and "RN02" in msg


def test_rn02_rascunho_edita_se_normalmente(sql):
    sql.exec("UPDATE versao_parametro SET valor_nominal=122, valor_max=126 "
             "WHERE id_versao=7 AND id_parametro=8")
    sql.exec("INSERT INTO versao_parametro VALUES (7, 1, 220, 210, 230)")
    sql.exec("DELETE FROM versao_parametro WHERE id_versao=7 AND id_parametro=1")
    assert sql.um("SELECT valor_nominal FROM versao_parametro "
                  "WHERE id_versao=7 AND id_parametro=8")["valor_nominal"] == 122


def test_rn03_numeracao_sequencial_e_identidade_fixa(sql):
    nova = sql.exec("INSERT INTO versao_receita (id_receita, id_criador) VALUES (2, 3)")
    assert sql.um("SELECT numero_versao AS n FROM versao_receita WHERE id_versao=%s", (nova,))["n"] == 3
    codigo, msg = sql.erro("INSERT INTO versao_receita (id_receita, numero_versao, id_criador) "
                           "VALUES (2, 1, 3)")
    assert codigo == DUPLICADO  # uq_versao_numero
    codigo, msg = sql.erro("UPDATE versao_receita SET id_criador=2 WHERE id_versao=7")
    assert codigo == SIGNAL and "RN03" in msg


def test_rn01_versao_nasce_em_rascunho(sql):
    nova = sql.exec("INSERT INTO versao_receita (id_receita, id_criador, estado, id_aprovador) "
                    "VALUES (1, 2, 'APROVADA', 4)")
    linha = sql.um("SELECT estado, id_aprovador FROM versao_receita WHERE id_versao=%s", (nova,))
    assert linha == {"estado": "RASCUNHO", "id_aprovador": None}


@pytest.mark.parametrize("id_versao, novo_estado", [
    (7, "APROVADA"),    # rascunho não salta a revisão
    (7, "OBSOLETA"),
    (3, "RASCUNHO"),    # não se volta atrás
    (3, "OBSOLETA"),
    (2, "EM_REVISAO"),
    (5, "APROVADA"),    # versão rejeitada é um estado final
    (1, "APROVADA"),    # versão obsoleta é um estado final
])
def test_rn01_transicoes_proibidas(sql, id_versao, novo_estado):
    extra = ", id_aprovador=4" if novo_estado == "APROVADA" else ""
    codigo, msg = sql.erro(f"UPDATE versao_receita SET estado=%s{extra} WHERE id_versao=%s",
                           (novo_estado, id_versao))
    assert codigo == SIGNAL and "RN01" in msg


def test_rn01_ciclo_completo_permitido(sql):
    nova = sql.exec("INSERT INTO versao_receita (id_receita, id_criador) VALUES (3, 3)")
    sql.exec("INSERT INTO versao_parametro VALUES (%s, 8, 125, 120, 130)", (nova,))
    sql.exec("UPDATE versao_receita SET estado='EM_REVISAO' WHERE id_versao=%s", (nova,))
    sql.exec("UPDATE versao_receita SET estado='APROVADA', id_aprovador=4 WHERE id_versao=%s", (nova,))
    sql.exec("UPDATE versao_receita SET estado='OBSOLETA', motivo_obsolescencia='teste' "
             "WHERE id_versao=%s", (nova,))
    linha = sql.um("SELECT estado, submetida_em, decidida_em, obsoleta_em FROM versao_receita "
                   "WHERE id_versao=%s", (nova,))
    assert linha["estado"] == "OBSOLETA"
    assert linha["submetida_em"] and linha["decidida_em"] and linha["obsoleta_em"]


def test_rn05_rejeicao_exige_comentario_e_obsolescencia_exige_motivo(sql):
    codigo, msg = sql.erro("UPDATE versao_receita SET estado='REJEITADA', id_aprovador=4 "
                           "WHERE id_versao=3")
    assert codigo == CHECK and "ck_rn05_rejeicao_com_comentario" in msg
    codigo, msg = sql.erro("UPDATE versao_receita SET estado='REJEITADA', id_aprovador=4, "
                           "comentario_decisao='   ' WHERE id_versao=3")
    assert codigo == CHECK
    codigo, msg = sql.erro("UPDATE versao_receita SET estado='OBSOLETA' WHERE id_versao=2")
    assert codigo == CHECK and "ck_rn05_obsolescencia_com_motivo" in msg


def test_rn06_submeter_exige_parametros(sql):
    nova = sql.exec("INSERT INTO versao_receita (id_receita, id_criador) VALUES (1, 2)")
    codigo, msg = sql.erro("UPDATE versao_receita SET estado='EM_REVISAO' WHERE id_versao=%s", (nova,))
    assert codigo == SIGNAL and "RN06" in msg


def test_rn07_limites_absolutos_e_coerencia(sql):  # T6
    codigo, msg = sql.erro("UPDATE versao_parametro SET valor_nominal=255, valor_max=260 "
                           "WHERE id_versao=7 AND id_parametro=8")
    assert codigo == SIGNAL and "RN07" in msg
    codigo, msg = sql.erro("INSERT INTO versao_parametro VALUES (7, 7, 20, 10, 5)")
    assert codigo == CHECK and "ck_rn07_min_nominal_max" in msg
    codigo, msg = sql.erro("INSERT INTO versao_parametro VALUES (7, 7, 20, 3, 25)")  # mínimo abaixo de 5
    assert codigo == SIGNAL and "RN07" in msg


def test_rn08_parametro_so_uma_vez_por_versao(sql):
    codigo, msg = sql.erro("INSERT INTO versao_parametro VALUES (7, 8, 125, 120, 130)")
    assert codigo == DUPLICADO


def test_rn09_so_versoes_aprovadas_e_maquinas_ativas(sql):  # T3
    codigo, msg = sql.erro("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) "
                           "VALUES (5, 3, 2)")
    assert codigo == SIGNAL and "RN09" in msg and "aprovadas" in msg
    codigo, msg = sql.erro("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) "
                           "VALUES (4, 2, 2)")  # EXT-01 está em manutenção
    assert codigo == SIGNAL and "RN09" in msg and "ativas" in msg


def test_rn10_uma_atribuicao_aberta_por_maquina_e_receita(sql):  # T4
    codigo, msg = sql.erro("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) "
                           "VALUES (1, 2, 2)")
    assert codigo == SIGNAL and "RN10" in msg
    # outra máquina, ou outra receita na mesma máquina, é permitido
    sql.exec("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) VALUES (5, 2, 2)")
    sql.exec("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) VALUES (1, 4, 2)")


def test_rn11_obsoletar_termina_atribuicoes_em_aberto(sql):
    abertas = sql.um("SELECT COUNT(*) AS n FROM atribuicao WHERE id_versao=2 AND data_fim IS NULL")["n"]
    assert abertas == 2
    sql.exec("UPDATE versao_receita SET estado='OBSOLETA', motivo_obsolescencia='teste' WHERE id_versao=2")
    assert sql.um("SELECT COUNT(*) AS n FROM atribuicao WHERE id_versao=2 AND data_fim IS NULL")["n"] == 0
    assert sql.um("SELECT COUNT(*) AS n FROM vw_receitas_vigentes WHERE id_versao=2")["n"] == 0


def test_rn11_atribuicao_so_se_termina(sql):
    codigo, msg = sql.erro("UPDATE atribuicao SET id_maquina=5 WHERE id_atribuicao=3")
    assert codigo == SIGNAL and "RN11" in msg
    codigo, msg = sql.erro("UPDATE atribuicao SET data_fim=NULL WHERE id_atribuicao=1")
    assert codigo == SIGNAL and "RN11" in msg
    sql.exec("UPDATE atribuicao SET data_fim=NOW() WHERE id_atribuicao=3")


def test_rn12_execucao_exige_atribuicao_vigente(sql):  # T5
    codigo, msg = sql.erro("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) "
                           "VALUES ('L-TESTE-1', 1, 5)")
    assert codigo == SIGNAL and "RN12" in msg
    nova = sql.exec("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) "
                    "VALUES ('L-TESTE-2', 4, 5)")
    assert sql.um("SELECT estado FROM execucao WHERE id_execucao=%s", (nova,))["estado"] == "EM_CURSO"


def test_rn12_um_lote_em_curso_por_maquina(sql):
    codigo, msg = sql.erro("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) "
                           "VALUES ('L-TESTE-4', 3, 5)")  # a INJ-01 já tem o L2612-001 em curso
    assert codigo == SIGNAL and "RN12" in msg and "em curso" in msg
    sql.exec("UPDATE execucao SET estado='CONCLUIDA', quantidade=10 WHERE id_execucao=7")
    sql.exec("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) VALUES ('L-TESTE-4', 3, 5)")


def test_rn12_execucao_recusada_em_maquina_fora_de_servico(sql):
    sql.exec("UPDATE maquina SET estado='EM_MANUTENCAO' WHERE id_maquina=1")
    codigo, msg = sql.erro("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) "
                           "VALUES ('L-TESTE-3', 3, 5)")
    assert codigo == SIGNAL and "RN12" in msg and "máquina" in msg


def test_rn13_execucao_terminada_nao_se_altera(sql):  # T8
    codigo, msg = sql.erro("UPDATE execucao SET quantidade=1 WHERE id_execucao=1")
    assert codigo == SIGNAL and "RN13" in msg
    # execução em curso: pode concluir-se, a data de fim fica preenchida
    sql.exec("UPDATE execucao SET estado='CONCLUIDA', quantidade=100 WHERE id_execucao=7")
    assert sql.um("SELECT fim FROM execucao WHERE id_execucao=7")["fim"] is not None
    codigo, msg = sql.erro("UPDATE execucao SET observacoes='depois' WHERE id_execucao=7")
    assert codigo == SIGNAL and "RN13" in msg


def test_rn13_conclusao_exige_quantidade(sql):
    codigo, msg = sql.erro("UPDATE execucao SET estado='CONCLUIDA' WHERE id_execucao=7")
    assert codigo == CHECK and "ck_execucao_quantidade" in msg


def test_rn14_codigo_de_lote_unico(sql):
    codigo, msg = sql.erro("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) "
                           "VALUES ('L2610-001', 4, 5)")
    assert codigo == DUPLICADO and "uq_execucao_lote" in msg


def test_rn15_auditoria_so_se_insere(sql):  # T7
    codigo, msg = sql.erro("UPDATE auditoria SET detalhe='alterado' WHERE id_auditoria=1")
    assert codigo == SIGNAL and "RN15" in msg
    codigo, msg = sql.erro("DELETE FROM auditoria WHERE id_auditoria=1")
    assert codigo == SIGNAL and "RN15" in msg
    sql.exec("INSERT INTO auditoria (id_utilizador, acao, entidade, id_entidade, detalhe) "
             "VALUES (1, 'TESTE', 'VERSAO', 1, 'inserir é permitido')")


def test_rn16_nao_se_apagam_dados_com_historico(sql):
    for tabela, chave in (("utilizador", 2), ("maquina", 1), ("receita", 1), ("parametro", 1)):
        codigo, msg = sql.erro(f"DELETE FROM {tabela} WHERE id_{tabela}=%s", (chave,))
        assert codigo == FK_PAI, tabela


def test_rn16_parametro_desativado_nao_entra_em_versoes(sql):
    sql.exec("UPDATE parametro SET ativo=FALSE WHERE id_parametro=7")
    codigo, msg = sql.erro("INSERT INTO versao_parametro VALUES (7, 7, 20, 18, 22)")
    assert codigo == SIGNAL and "RN16" in msg


def test_conta_da_aplicacao_tem_privilegios_minimos(sql, bd_nome):
    for host in ("localhost", "%"):
        concessoes = " ".join(
            l[next(iter(l))] for l in sql.todos(
                "SHOW GRANTS FOR 'gesrec_app'@%s", (host,)
            )
        )
        for proibido in ("DROP", "ALTER", "CREATE", "ALL PRIVILEGES"):
            assert proibido not in concessoes
        # sem DELETE nas tabelas com histórico
        assert re.search(r"DELETE ON `%s`\.`versao_parametro`" % bd_nome, concessoes)
        assert not re.search(r"DELETE[^`]*ON `%s`\.`(receita|utilizador|execucao|auditoria)`" % bd_nome,
                             concessoes)


# ------------------------------------------------------------------ consultas

def consultas_do_script():
    texto = (RAIZ / "db" / "gesrec_schema.sql").read_text(encoding="utf-8")
    seccao = texto.split("-- 7. Consultas de demonstração")[1].split("-- 8. Testes")[0]
    consultas = {}
    for m in re.finditer(r"^-- (Q\d) [^\n]*\n(.*?);\s*$", seccao, re.S | re.M):
        consultas[m.group(1)] = m.group(2).strip()
    return consultas


def test_as_oito_consultas_existem():
    assert sorted(consultas_do_script()) == [f"Q{i}" for i in range(1, 9)]


@pytest.mark.parametrize("nome, linhas", [("Q1", 4), ("Q2", 7), ("Q3", 3), ("Q4", 7),
                                          ("Q5", 7), ("Q6", 4), ("Q7", 1), ("Q8", 13)])
def test_consultas_devolvem_o_esperado(sql, nome, linhas):
    resultado = sql.todos(consultas_do_script()[nome])
    assert len(resultado) == linhas, nome


def test_q4_diferencas_entre_versoes(sql):
    diferencas = {l["parametro"]: l["diferenca"] for l in sql.todos(consultas_do_script()["Q4"])}
    assert diferencas["Tempo de ciclo"] == "acrescentado"
    assert diferencas["Temperatura do cilindro"] == "alterado"
    assert diferencas["Velocidade de injeção"] == "igual"


def test_q7_e_q6_valores(sql):
    assert sql.todos(consultas_do_script()["Q7"])[0]["codigo"] == "INJ-05"
    pecas = {(l["receita"], l["numero_versao"]): (l["execucoes"], l["pecas"])
             for l in sql.todos(consultas_do_script()["Q6"])}
    assert pecas[("REC-001", 1)] == (2, Decimal(8100))
    assert pecas[("REC-001", 2)] == (3, Decimal(5600))


def test_ciclo_de_vida_completo_numa_transacao(sql):
    """Uma versão nova percorre tudo, desde o rascunho até ao lote concluído."""
    versao = sql.exec("INSERT INTO versao_receita (id_receita, id_criador, notas) VALUES (3, 3, 'teste')")
    sql.exec("INSERT INTO versao_parametro VALUES (%s, 8, 125, 120, 130), (%s, 9, 80, 75, 85)",
             (versao, versao))
    sql.exec("UPDATE versao_receita SET estado='EM_REVISAO' WHERE id_versao=%s", (versao,))
    sql.exec("UPDATE versao_receita SET estado='APROVADA', id_aprovador=4 WHERE id_versao=%s", (versao,))
    # a receita já tem a versão 1 atribuída à estufa; termina-se e atribui-se a nova
    sql.exec("UPDATE atribuicao SET data_fim=NOW() WHERE id_atribuicao=6")
    atribuicao = sql.exec("INSERT INTO atribuicao (id_maquina, id_versao, id_atribuidor) VALUES (3, %s, 2)",
                          (versao,))
    execucao = sql.exec("INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador) "
                        "VALUES ('L-CICLO-1', %s, 6)", (atribuicao,))
    sql.exec("UPDATE execucao SET estado='CONCLUIDA', quantidade=250 WHERE id_execucao=%s", (execucao,))
    linhas = sql.todos("SELECT parametro FROM vw_rastreabilidade_lote WHERE codigo_lote='L-CICLO-1'")
    assert len(linhas) == 2
