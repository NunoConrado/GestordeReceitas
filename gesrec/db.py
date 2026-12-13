"""Acesso à base de dados (camada de dados).

Todas as consultas usam parâmetros (%s), nunca texto colado, por causa da injeção de SQL (RS08).
A ligação é da conta gesrec_app, que só tem os privilégios de que precisa (RS09).
"""
import re
from contextlib import contextmanager

import pymysql
import pymysql.cursors
from flask import current_app, g

from .erros import ErroRegra

# Mensagens para as restrições CHECK e UNIQUE, que não trazem texto em português.
MENSAGENS_CHECK = {
    "ck_rn04_criador_diferente_aprovador": "RN04: quem cria uma versão não a pode aprovar nem rejeitar.",
    "ck_rn05_rejeicao_com_comentario": "RN05: a rejeição precisa de um comentário.",
    "ck_rn05_obsolescencia_com_motivo": "RN05: a obsolescência precisa de um motivo.",
    "ck_rn07_min_nominal_max": "RN07: o mínimo, o nominal e o máximo têm de estar por esta ordem (mínimo ≤ nominal ≤ máximo).",
    "ck_rn01_decisao_com_aprovador": "RN01: o estado da versão não é coerente com a decisão registada.",
    "ck_atribuicao_datas": "A data de fim não pode ser anterior à data de início.",
    "ck_execucao_quantidade": "Indique a quantidade produzida para concluir o lote.",
    "ck_execucao_datas": "A data de fim não pode ser anterior à de início.",
    "ck_parametro_limites": "O limite absoluto mínimo não pode ser maior do que o máximo.",
    "ck_utilizador_username": "O nome de utilizador precisa de pelo menos 3 caracteres.",
}
MENSAGENS_UNIQUE = {
    "uq_utilizador_username": "Já existe um utilizador com esse nome de utilizador.",
    "uq_utilizador_email": "Já existe um utilizador com esse e-mail.",
    "uq_maquina_codigo": "Já existe uma máquina com esse código.",
    "uq_parametro_nome": "Já existe um parâmetro com esse nome.",
    "uq_receita_codigo": "Já existe uma receita com esse código.",
    "uq_execucao_lote": "RN14: já existe um lote com esse código.",
    "uq_versao_numero": "Já existe uma versão com esse número nesta receita.",
    "PRIMARY": "RN08: este parâmetro já está na versão.",
}


def traduzir_erro(erro):
    """Converte um erro da base de dados numa mensagem em português, quando possível."""
    codigo = erro.args[0] if erro.args else 0
    texto = str(erro.args[1]) if len(erro.args) > 1 else ""
    if codigo == 1644:  # SIGNAL dos gatilhos: a mensagem já vem em português, com o código da regra
        return ErroRegra(texto)
    if codigo == 3819:
        nome = re.search(r"'([^']+)'", texto)
        return ErroRegra(MENSAGENS_CHECK.get(nome.group(1) if nome else "", "Os dados não cumprem uma regra da base de dados."))
    if codigo == 1062:
        nome = re.search(r"for key '(?:[^.']+\.)?([^']+)'", texto)
        return ErroRegra(MENSAGENS_UNIQUE.get(nome.group(1) if nome else "", "Já existe um registo com esses dados."))
    if codigo in (1451, 1452):
        return ErroRegra("RN16: não se apagam dados com histórico; desative-os em vez de os apagar.")
    return erro


class BD:
    """Ligação à base de dados, com as operações que a aplicação usa."""

    def __init__(self, ligacao):
        self.cx = ligacao

    def todos(self, sql, params=()):
        with self.cx.cursor() as cur:
            cur.execute(sql, params or None)
            return list(cur.fetchall())

    def um(self, sql, params=()):
        linhas = self.todos(sql, params)
        return linhas[0] if linhas else None

    def exec(self, sql, params=()):
        with self.cx.cursor() as cur:
            cur.execute(sql, params or None)
            return cur.lastrowid

    def atualizar(self, sql, params=()):
        """Executa um UPDATE ou DELETE e devolve o número de linhas afetadas."""
        with self.cx.cursor() as cur:
            return cur.execute(sql, params or None)

    def contar(self, sql, params=()):
        return int(self.um(sql, params)["n"])

    @contextmanager
    def transacao(self):
        """Tudo ou nada (RNF06): confirma no fim e desfaz tudo se alguma coisa falhar."""
        try:
            yield self
            self.cx.commit()
        except pymysql.MySQLError as erro:
            self.cx.rollback()
            traduzido = traduzir_erro(erro)
            if traduzido is erro:
                raise
            raise traduzido from erro
        except Exception:
            self.cx.rollback()
            raise

    def fechar(self):
        try:
            self.cx.rollback()
        finally:
            self.cx.close()


def abrir(config):
    return BD(pymysql.connect(
        host=config["DB_HOST"], port=config["DB_PORT"],
        user=config["DB_UTILIZADOR"], password=config["DB_PASSWORD"],
        database=config["DB_NOME"], charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor, autocommit=False,
    ))


def obter_bd():
    """A ligação do pedido atual (abre-se à primeira utilização)."""
    if "bd" not in g:
        g.bd = abrir(current_app.config)
    return g.bd


def fechar_bd(_erro=None):
    bd = g.pop("bd", None)
    if bd is not None:
        bd.fechar()
