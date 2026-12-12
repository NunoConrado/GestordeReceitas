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


def ligar_admin(base=None, **extra):
    return pymysql.connect(
        host=os.environ.get("GESREC_ADMIN_HOST", "127.0.0.1"),
        port=int(os.environ.get("GESREC_ADMIN_PORT", "3306")),
        user=os.environ.get("GESREC_ADMIN_USER", "root"),
        password=os.environ.get("GESREC_ADMIN_PASSWORD", ""),
        database=base or BD_TESTE,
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
            cur.execute(sql, params or None)  # sem parâmetros, o «%» do SQL não é tratado como marcador
            return list(cur.fetchall())

    def um(self, sql, params=()):
        linhas = self.todos(sql, params)
        return linhas[0] if linhas else None

    def exec(self, sql, params=()):
        with self.cx.cursor() as cur:
            cur.execute(sql, params or None)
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


# ------------------------------------------------------------ testes da aplicação
# Têm uma base de dados própria (gesrec_teste_app), para não misturar o que a aplicação
# grava com os dados de exemplo que os testes da base de dados esperam encontrar.

BD_APP = os.environ.get("GESREC_TEST_DB_APP", "gesrec_teste_app")
SENHA = "GesRec2026!"


@pytest.fixture(scope="module")
def app():
    import bcrypt
    from gesrec import create_app

    carregar_bd.carregar(BD_APP)
    cx = ligar_admin(BD_APP, autocommit=True)
    with cx.cursor() as cur:
        cur.execute("SELECT password_hash FROM utilizador WHERE username = 'admin'")
        original = cur.fetchone()["password_hash"]
        # a palavra-passe de demonstração anunciada no script tem de ser mesmo a do resumo guardado
        assert bcrypt.checkpw(SENHA.encode(), original.encode())
        # para os testes serem rápidos, as contas passam a usar bcrypt com custo mínimo
        cur.execute("UPDATE utilizador SET password_hash = %s",
                    (bcrypt.hashpw(SENHA.encode(), bcrypt.gensalt(4)).decode(),))
    cx.close()
    return create_app({"DB_NOME": BD_APP, "BCRYPT_ROUNDS": 4, "SECRET_KEY": "chave-de-teste",
                       "SESSAO_MINUTOS": 30})


@pytest.fixture
def db_app(app):
    """Consulta direta à base de dados da aplicação, para confirmar o que ficou gravado."""
    cx = ligar_admin(BD_APP, autocommit=True)
    yield Resultado(cx)
    cx.close()


class Cliente:
    """Navegador de teste: guarda a sessão e junta o código CSRF aos formulários."""

    def __init__(self, app):
        self.c = app.test_client()

    def token(self):
        with self.c.session_transaction() as s:
            if "csrf" not in s:
                self.c.get("/entrar")
        with self.c.session_transaction() as s:
            return s.get("csrf")

    def get(self, url, **kw):
        return self.c.get(url, **kw)

    def post(self, url, dados=None, csrf=True, **kw):
        d = dict(dados or {})
        if csrf and "csrf" not in d:
            d["csrf"] = self.token()
        return self.c.post(url, data=d, **kw)

    def entrar(self, username, senha=SENHA):
        return self.post("/entrar", {"username": username, "password": senha})


@pytest.fixture
def anonimo(app):
    return Cliente(app)


@pytest.fixture
def entrar(app):
    def _entrar(username):
        cli = Cliente(app)
        r = cli.entrar(username)
        assert r.status_code == 302, f"o início de sessão de {username} falhou"
        return cli
    return _entrar
