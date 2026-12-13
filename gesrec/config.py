"""Configuração da aplicação.

Os valores vêm de variáveis de ambiente e, se existir, do ficheiro .env na raiz do projeto
(ver .env.example). Nunca se guardam palavras-passe no código.
"""
import os
from pathlib import Path


def carregar_env(caminho=None):
    """Lê o ficheiro .env (linhas CHAVE=valor) sem sobrepor variáveis já definidas."""
    caminho = Path(caminho) if caminho else Path(__file__).resolve().parents[1] / ".env"
    if not caminho.is_file():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, _, valor = linha.partition("=")
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


def ler_configuracao():
    carregar_env()
    env = os.environ.get
    return {
        "SECRET_KEY": env("GESREC_SECRET_KEY", "chave-de-desenvolvimento-trocar"),
        "DB_HOST": env("GESREC_DB_HOST", "127.0.0.1"),
        "DB_PORT": int(env("GESREC_DB_PORT", "3306")),
        "DB_UTILIZADOR": env("GESREC_DB_USER", "gesrec_app"),
        "DB_PASSWORD": env("GESREC_DB_PASSWORD", "Gesrec_App_2026"),
        "DB_NOME": env("GESREC_DB_NAME", "gesrec"),
        # RS06: a sessão termina ao fim de 30 minutos sem atividade
        "SESSAO_MINUTOS": int(env("GESREC_SESSAO_MINUTOS", "30")),
        # RS03: 5 tentativas falhadas seguidas bloqueiam a conta durante 15 minutos
        "BLOQUEIO_TENTATIVAS": int(env("GESREC_BLOQUEIO_TENTATIVAS", "5")),
        "BLOQUEIO_MINUTOS": int(env("GESREC_BLOQUEIO_MINUTOS", "15")),
        "BCRYPT_ROUNDS": int(env("GESREC_BCRYPT_ROUNDS", "12")),
        # RS07: com HTTPS ligado, o cookie de sessão só viaja cifrado
        "COOKIE_SEGURO": env("GESREC_HTTPS", "0") == "1",
        "ITENS_POR_PAGINA": int(env("GESREC_ITENS_POR_PAGINA", "15")),
        # RS16: o ecrã de entrada só mostra os utilizadores e a palavra-passe de exemplo numa instalação de demonstração
        "MODO_DEMONSTRACAO": env("GESREC_DEMO", "0") == "1",
    }
