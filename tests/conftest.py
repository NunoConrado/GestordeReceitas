"""Configuração comum dos testes.

Os testes usam uma base de dados própria (gesrec_teste), criada de raiz a partir do
script db/gesrec_schema.sql, por isso nunca tocam na base de dados gesrec.

Variáveis de ambiente (valores por omissão entre parênteses):
    GESREC_ADMIN_HOST (127.0.0.1), GESREC_ADMIN_PORT (3306), GESREC_ADMIN_USER (root),
    GESREC_ADMIN_PASSWORD (vazia): conta que cria a base de dados de teste.
    GESREC_TEST_DB (gesrec_teste): nome da base de dados de teste.
"""
import os
import sys
from pathlib import Path

import pymysql
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "db"))

import carregar_bd  # noqa: E402

BD_TESTE = os.environ.get("GESREC_TEST_DB", "gesrec_teste")


def ligar_admin(**extra):
    return pymysql.connect(
        host=os.environ.get("GESREC_ADMIN_HOST", "127.0.0.1"),
        port=int(os.environ.get("GESREC_ADMIN_PORT", "3306")),
        user=os.environ.get("GESREC_ADMIN_USER", "root"),
        password=os.environ.get("GESREC_ADMIN_PASSWORD", ""),
        database=BD_TESTE,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        **extra,
    )


@pytest.fixture(scope="session")
def bd_nome():
    """Recria a base de dados de teste uma vez por sessão."""
    carregar_bd.carregar(BD_TESTE)
    return BD_TESTE


@pytest.fixture
def bd(bd_nome):
    """Ligação com transação: o que cada teste fizer desfaz-se no fim."""
    cx = ligar_admin(autocommit=False)
    yield cx
    cx.rollback()
    cx.close()


class Resultado:
    """Ajuda a executar SQL nos testes e a ler o erro devolvido pela base de dados."""

    def __init__(self, cx):
        self.cx = cx

    def todos(self, sql, params=()):
        with self.cx.cursor() as cur:
            cur.execute(sql, params)
            return list(cur.fetchall())

    def um(self, sql, params=()):
        linhas = self.todos(sql, params)
        return linhas[0] if linhas else None

    def exec(self, sql, params=()):
        with self.cx.cursor() as cur:
            cur.execute(sql, params)
            return cur.lastrowid

    def erro(self, sql, params=()):
        """Executa a instrução, que tem de falhar, e devolve (código, mensagem)."""
        with pytest.raises(pymysql.MySQLError) as e:
            with self.cx.cursor() as cur:
                cur.execute(sql, params)
        return e.value.args[0], str(e.value.args[1])


@pytest.fixture
def sql(bd):
    return Resultado(bd)
