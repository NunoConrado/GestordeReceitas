"""Carrega o script gesrec_schema.sql num servidor MySQL, sem precisar do Workbench.

Uso:
    python db/carregar_bd.py                      # recria a base de dados gesrec
    python db/carregar_bd.py --bd gesrec_teste    # recria outra base de dados (para testes)

A ligação lê as variáveis GESREC_ADMIN_HOST, GESREC_ADMIN_PORT, GESREC_ADMIN_USER e
GESREC_ADMIN_PASSWORD (por omissão: 127.0.0.1, 3306, root e sem palavra-passe). O
utilizador tem de poder criar bases de dados e contas. ATENÇÃO: apaga a base de dados.
"""
import argparse
import os
import re
import sys
from pathlib import Path

import pymysql

SCRIPT = Path(__file__).with_name("gesrec_schema.sql")


def separar_instrucoes(texto):
    """Divide o script em instruções, respeitando as linhas DELIMITER do Workbench."""
    delimitador = ";"
    atual = []
    instrucoes = []
    for linha in texto.splitlines():
        if linha.strip().upper().startswith("DELIMITER "):
            delimitador = linha.strip().split(None, 1)[1]
            continue
        sem_espacos = linha.rstrip()
        if not atual and (not sem_espacos.strip() or sem_espacos.strip().startswith("--")):
            continue  # linhas vazias e comentários entre instruções
        atual.append(linha)
        if sem_espacos.endswith(delimitador):
            instrucao = "\n".join(atual).rstrip()
            instrucoes.append(instrucao[: -len(delimitador)].rstrip())
            atual = []
    if "".join(atual).strip():
        instrucoes.append("\n".join(atual).strip())
    return instrucoes


def adaptar_nome_bd(instrucao, nome_bd):
    """Troca o nome gesrec pelo nome pedido nas instruções que o mencionam."""
    if nome_bd == "gesrec":
        return instrucao
    if re.match(r"\s*(DROP DATABASE|CREATE DATABASE|USE)\b", instrucao, re.I) or re.match(
        r"\s*GRANT\b", instrucao, re.I
    ):
        return re.sub(r"\bgesrec\b(?!_)", nome_bd, instrucao)
    return instrucao


def ligar(**extra):
    return pymysql.connect(
        host=os.environ.get("GESREC_ADMIN_HOST", "127.0.0.1"),
        port=int(os.environ.get("GESREC_ADMIN_PORT", "3306")),
        user=os.environ.get("GESREC_ADMIN_USER", "root"),
        password=os.environ.get("GESREC_ADMIN_PASSWORD", ""),
        charset="utf8mb4",
        autocommit=True,
        **extra,
    )


def carregar(nome_bd="gesrec", caminho=SCRIPT):
    """Executa o script todo e devolve o número de instruções executadas."""
    texto = Path(caminho).read_text(encoding="utf-8")
    instrucoes = [adaptar_nome_bd(i, nome_bd) for i in separar_instrucoes(texto)]
    cx = ligar()
    try:
        with cx.cursor() as cur:
            for instrucao in instrucoes:
                cur.execute(instrucao)
                while cur.nextset():  # as consultas Q1 a Q8 devolvem resultados
                    pass
    finally:
        cx.close()
    return len(instrucoes)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--bd", default="gesrec", help="nome da base de dados a criar")
    args = ap.parse_args()
    try:
        n = carregar(args.bd)
    except pymysql.MySQLError as erro:
        print(f"Erro ao executar o script: {erro}", file=sys.stderr)
        sys.exit(1)
    print(f"Script executado: {n} instruções. Base de dados «{args.bd}» pronta.")
