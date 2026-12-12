"""Mede o desempenho da GesRec com muitos dados (RNF01 e RNF02).

O que faz:
  1. cria a base de dados gesrec_perf a partir do script db/gesrec_schema.sql (apaga-a se já existir);
  2. tira os gatilhos para encher as tabelas depressa (as linhas inseridas respeitam à mesma as chaves
     estrangeiras e as restrições CHECK) e volta a criá-los no fim, tal como estão no script;
  3. mede, com a conta gesrec_app (a mesma da aplicação), o tempo das consultas e das operações que a
     aplicação usa, chamando as próprias funções da camada de serviços.

Uso (as mesmas variáveis de ambiente dos testes):
    export GESREC_ADMIN_USER=... GESREC_ADMIN_PASSWORD=...
    python scripts/medir_desempenho.py                 # 10 000 versões e 100 000 execuções
    python scripts/medir_desempenho.py --versoes 2000 --execucoes 20000

Os números dependem da máquina e do MySQL; o relatório indica onde foram medidos.
"""
import argparse
import json
import os
import platform
import random
import statistics
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "db"))

import pymysql  # noqa: E402
import pymysql.cursors  # noqa: E402

import carregar_bd  # noqa: E402
from gesrec.db import BD  # noqa: E402
from gesrec.servicos import auditoria, producao, receitas  # noqa: E402

BD_PERF = "gesrec_perf"
LIMITE_S = 2.0  # RNF01: consultas de listagem e de rastreabilidade em menos de 2 s
LIMITE_GUARDAR_S = 3.0  # RNF02: gravar uma versão com 50 parâmetros em menos de 3 s


def ligar(utilizador, palavra_passe, **extra):
    return pymysql.connect(host=os.environ.get("GESREC_ADMIN_HOST", "127.0.0.1"),
                           port=int(os.environ.get("GESREC_ADMIN_PORT", "3306")),
                           user=utilizador, password=palavra_passe, database=BD_PERF, charset="utf8mb4",
                           cursorclass=pymysql.cursors.DictCursor, **extra)


def em_blocos(cx, sql, linhas, tamanho=5000):
    with cx.cursor() as cur:
        for i in range(0, len(linhas), tamanho):
            cur.executemany(sql, linhas[i:i + tamanho])
        cx.commit()


# ---------------------------------------------------------------- preparação dos dados

def preparar(n_versoes, n_execucoes, n_auditoria, semente=2026):
    rnd = random.Random(semente)
    t0 = time.perf_counter()
    carregar_bd.carregar(BD_PERF)
    admin = ligar(os.environ.get("GESREC_ADMIN_USER", "root"), os.environ.get("GESREC_ADMIN_PASSWORD", ""))
    with admin.cursor() as cur:
        cur.execute("SELECT trigger_name AS nome FROM information_schema.triggers WHERE trigger_schema = %s", (BD_PERF,))
        for linha in cur.fetchall():
            cur.execute(f"DROP TRIGGER {linha['nome']}")
    admin.commit()

    agora = datetime(2026, 12, 12, 12, 0, 0)
    n_rec = n_versoes // 10

    # parâmetros: o catálogo passa a ter 60, para poder gravar uma versão com 50
    em_blocos(admin, "INSERT INTO parametro (id_parametro, nome, unidade, limite_abs_min, limite_abs_max) VALUES (%s, %s, %s, %s, %s)",
              [(i, f"Parâmetro de teste {i:03d}", "u", 0, 100000) for i in range(10, 61)])
    # máquinas: 50 no total
    em_blocos(admin, "INSERT INTO maquina (id_maquina, codigo, designacao, tipo, localizacao, estado) VALUES (%s, %s, %s, %s, %s, 'ATIVA')",
              [(i, f"MQ-{i:03d}", f"Máquina de teste {i}", "Injeção de plástico", "Pavilhão A") for i in range(6, 51)])
    # receitas
    em_blocos(admin, "INSERT INTO receita (id_receita, codigo, nome, produto, descricao, criada_em) VALUES (%s, %s, %s, %s, %s, %s)",
              [(100 + i, f"REC-{1000 + i}", f"Receita de teste {i}", f"Produto de teste {i}", "Receita gerada para a medição.",
                agora - timedelta(days=400)) for i in range(1, n_rec + 1)])

    # versões: 1 a 7 obsoletas, 8 aprovada, 9 rejeitada, 10 em revisão (as pares) ou rascunho (as ímpares)
    versoes, parametros, aprovadas = [], [], {}
    for i in range(1, n_rec + 1):
        id_rec = 100 + i
        for k in range(1, 11):
            id_versao = 1000 + (i - 1) * 10 + k
            criada = agora - timedelta(days=400 - i % 300 - k)
            submetida = criada + timedelta(days=1)
            decidida = criada + timedelta(days=3)
            estado = "OBSOLETA" if k <= 7 else "APROVADA" if k == 8 else "REJEITADA" if k == 9 else ("EM_REVISAO" if i % 2 == 0 else "RASCUNHO")
            decidida_em = decidida if estado in ("OBSOLETA", "APROVADA", "REJEITADA") else None
            aprovador = 4 if decidida_em else None
            submetida_em = None if estado == "RASCUNHO" else submetida
            comentario = "Fora das tolerâncias do fornecedor." if estado == "REJEITADA" else None
            obsoleta_em = decidida + timedelta(days=20) if estado == "OBSOLETA" else None
            motivo = "Substituída por uma versão mais recente." if estado == "OBSOLETA" else None
            versoes.append((id_versao, id_rec, k, estado, "Versão gerada para a medição.", 2 + (k % 2), criada, submetida_em,
                            aprovador, decidida_em, comentario, obsoleta_em, motivo))
            for pid in rnd.sample(range(1, 61), 8):
                nom = rnd.randint(100, 900)
                parametros.append((id_versao, pid, nom, nom - 5, nom + 5))
            if estado == "APROVADA":
                aprovadas[id_rec] = id_versao
    em_blocos(admin, "INSERT INTO versao_receita (id_versao, id_receita, numero_versao, estado, notas, id_criador, criada_em, "
                     "submetida_em, id_aprovador, decidida_em, comentario_decisao, obsoleta_em, motivo_obsolescencia) "
                     "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", versoes)
    em_blocos(admin, "INSERT INTO versao_parametro (id_versao, id_parametro, valor_nominal, valor_min, valor_max) VALUES (%s, %s, %s, %s, %s)", parametros)

    # atribuições: cada receita aprovada vigora em duas máquinas
    atribuicoes = []
    for i in range(1, n_rec + 1):
        for deslocamento in (0, 17):
            maquina = (i + deslocamento) % 50 + 1
            id_atrib = len(atribuicoes) + 100
            atribuicoes.append((id_atrib, maquina, aprovadas[100 + i], 2, agora - timedelta(days=380), None))
    em_blocos(admin, "INSERT INTO atribuicao (id_atribuicao, id_maquina, id_versao, id_atribuidor, data_inicio, data_fim) VALUES (%s, %s, %s, %s, %s, %s)", atribuicoes)

    # execuções (lotes) e auditoria
    lotes = []
    ids_atrib = [a[0] for a in atribuicoes]
    for k in range(1, n_execucoes + 1):
        inicio = agora - timedelta(minutes=rnd.randint(60, 60 * 24 * 360))
        interrompida = rnd.random() < 0.02
        lotes.append((f"LP{k:07d}", rnd.choice(ids_atrib), rnd.choice((5, 6)), inicio, inicio + timedelta(hours=8),
                      "INTERROMPIDA" if interrompida else "CONCLUIDA", rnd.randint(100, 5000)))
    em_blocos(admin, "INSERT INTO execucao (codigo_lote, id_atribuicao, id_operador, inicio, fim, estado, quantidade) VALUES (%s, %s, %s, %s, %s, %s, %s)", lotes)
    acoes = [("CRIAR_VERSAO", "VERSAO"), ("SUBMETER", "VERSAO"), ("APROVAR", "VERSAO"), ("INICIAR_LOTE", "EXECUCAO"),
             ("CONCLUIR_LOTE", "EXECUCAO"), ("LOGIN", "UTILIZADOR"), ("ATRIBUIR", "ATRIBUICAO")]
    linhas_aud = []
    for _ in range(n_auditoria):
        acao, entidade = rnd.choice(acoes)
        linhas_aud.append((agora - timedelta(minutes=rnd.randint(1, 60 * 24 * 360)), rnd.randint(1, 6), acao, entidade,
                           rnd.randint(1, 5000), "Registo gerado para a medição."))
    em_blocos(admin, "INSERT INTO auditoria (quando, id_utilizador, acao, entidade, id_entidade, detalhe) VALUES (%s, %s, %s, %s, %s, %s)", linhas_aud)

    # os gatilhos voltam, tal como no script
    texto = (RAIZ / "db" / "gesrec_schema.sql").read_text(encoding="utf-8")
    with admin.cursor() as cur:
        n_gatilhos = 0
        for instrucao in carregar_bd.separar_instrucoes(texto):
            if instrucao.lstrip().upper().startswith("CREATE TRIGGER"):
                cur.execute(instrucao)
                n_gatilhos += 1
        for tabela in ("utilizador", "maquina", "parametro", "receita", "versao_receita", "versao_parametro",
                       "atribuicao", "execucao", "auditoria"):
            cur.execute(f"ANALYZE TABLE {tabela}")
            cur.fetchall()
    admin.commit()
    with admin.cursor() as cur:
        contagens = {}
        for tabela in ("receita", "versao_receita", "versao_parametro", "maquina", "atribuicao", "execucao", "auditoria"):
            cur.execute(f"SELECT COUNT(*) AS n FROM {tabela}")
            contagens[tabela] = cur.fetchone()["n"]
        cur.execute("SELECT @@version AS v")
        versao_mysql = cur.fetchone()["v"]
    admin.close()
    return contagens, n_gatilhos, versao_mysql, time.perf_counter() - t0


# ---------------------------------------------------------------- medições

def medir(nome, funcao, repeticoes=7):
    """Corre a função uma vez para aquecer e depois `repeticoes` vezes. Devolve (nome, mediana, máximo) em segundos."""
    funcao()
    tempos = []
    for _ in range(repeticoes):
        t = time.perf_counter()
        funcao()
        tempos.append(time.perf_counter() - t)
    return nome, statistics.median(tempos), max(tempos)


def medicoes(bd, n_execucoes):
    ator = {"id_utilizador": 2}
    id_versao_ref = 1000 + 9 * 10 + 8   # versão aprovada da receita 10
    r = []
    r.append(medir("Receitas: 1.ª página", lambda: receitas.listar_receitas(bd)))
    r.append(medir("Receitas: pesquisa por «REC-15»", lambda: receitas.listar_receitas(bd, q="REC-15")))
    r.append(medir("Receitas: filtro por estado (aprovada)", lambda: receitas.listar_receitas(bd, estado="APROVADA")))
    r.append(medir("Fila de aprovações", lambda: receitas.listar_pendentes(bd)))
    r.append(medir("Ficha de uma versão", lambda: (receitas.obter_versao(bd, id_versao_ref), receitas.linhas_da_versao(bd, id_versao_ref),
                                                 receitas.maquinas_da_versao(bd, id_versao_ref))))
    r.append(medir("Histórico de versões de uma receita", lambda: receitas.listar_versoes(bd, 110)))
    r.append(medir("Comparar duas versões", lambda: receitas.comparar(bd, id_versao_ref - 1, id_versao_ref)))
    r.append(medir("Painel (totais)", lambda: producao.totais(bd)))
    r.append(medir("Atribuições em aberto: 1.ª página", lambda: producao.listar_atribuicoes(bd)))
    r.append(medir("Máquinas do operador", lambda: producao.maquinas_do_operador(bd)))
    r.append(medir("Receita vigente de uma máquina", lambda: producao.receita_da_maquina(bd, 10)))
    r.append(medir("Lotes: 1.ª página", lambda: producao.listar_lotes(bd)))
    r.append(medir("Lotes: pesquisa por código «LP00500»", lambda: producao.listar_lotes(bd, q="LP00500")))
    r.append(medir("Lotes: filtro por estado, máquina e período", lambda: producao.listar_lotes(
        bd, estado="CONCLUIDA", id_maquina=10, de="2026-06-01", ate="2026-12-01")))
    r.append(medir("Rastreabilidade de um lote", lambda: producao.rastreabilidade(bd, f"LP{n_execucoes // 2:07d}")))
    r.append(medir("Auditoria: 1.ª página", lambda: auditoria.listar(bd)))
    r.append(medir("Auditoria: filtro por entidade, ação e período", lambda: auditoria.listar(
        bd, entidade="VERSAO", acao="APROVAR", de="2026-06-01", ate="2026-12-01")))
    r.append(medir("Auditoria: pesquisa por utilizador", lambda: auditoria.listar(bd, utilizador="Moreira")))
    return r, ator


def medir_gravacao(bd, ator):
    """RNF02: grava uma versão com 50 parâmetros (os gatilhos estão ativos), numa versão em rascunho."""
    id_versao = bd.um("SELECT id_versao AS i FROM versao_receita WHERE estado = 'RASCUNHO' AND id_versao >= 1000 "
                      "ORDER BY id_versao LIMIT 1")["i"]
    postadas = {pid: {"nominal": "500", "min": "490", "max": "510"} for pid in range(10, 60)}
    t = time.perf_counter()
    receitas.guardar_versao(bd, ator, id_versao, postadas, notas="50 parâmetros")
    gravar = time.perf_counter() - t
    t = time.perf_counter()
    receitas.guardar_versao(bd, ator, id_versao, postadas, notas="50 parâmetros, outra vez")
    regravar = time.perf_counter() - t
    t = time.perf_counter()
    receitas.submeter(bd, ator, id_versao)
    submeter = time.perf_counter() - t
    return gravar, regravar, submeter


def medir_paginas(n_execucoes):
    """Páginas completas (consulta e HTML), pedidas à aplicação com o cliente de teste do Flask, já com sessão iniciada.
    Não inclui a rede nem o desenho no navegador."""
    from gesrec import create_app

    app = create_app({"DB_NOME": BD_PERF, "SECRET_KEY": "chave-de-medicao"})
    lote = f"LP{n_execucoes // 2:07d}"
    pedidos = {
        "rmoreira": ["/", "/receitas", "/receitas?q=REC-15", "/atribuicoes", "/versoes/1098", "/comparar?a=1097&b=1098"],
        "cpinto": ["/aprovacoes", "/lotes", "/lotes?q=LP00500", f"/lotes/{lote}", "/auditoria", "/auditoria?entidade=VERSAO&acao=APROVAR"],
        "tcosta": ["/operador", "/operador/maquina/10"],
        "admin": ["/utilizadores"],
    }
    r = []
    for utilizador, urls in pedidos.items():
        cli = app.test_client()
        cli.get("/entrar")
        with cli.session_transaction() as s:
            token = s["csrf"]
        resposta = cli.post("/entrar", data={"username": utilizador, "password": "GesRec2026!", "csrf": token})
        assert resposta.status_code == 302, f"o início de sessão de {utilizador} falhou"
        for url in urls:
            def pedir(cli=cli, url=url):
                resposta = cli.get(url)
                assert resposta.status_code == 200, (url, resposta.status_code)
            r.append(medir(f"{url}  ({utilizador})", pedir))
    return r


def exportacao_completa(bd):
    t = time.perf_counter()
    linhas, _ = producao.listar_lotes(bd, por_pagina=None)
    return len(linhas), time.perf_counter() - t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--versoes", type=int, default=10000)
    ap.add_argument("--execucoes", type=int, default=100000)
    ap.add_argument("--auditoria", type=int, default=300000)
    ap.add_argument("--sem-preparar", action="store_true", help="não recria a base de dados gesrec_perf (usa a que existe)")
    ap.add_argument("--json", help="guarda também os resultados neste ficheiro JSON")
    args = ap.parse_args()
    resumo = {"data": datetime.now().strftime("%d/%m/%Y %H:%M"), "sistema": platform.platform(),
              "processadores": os.cpu_count(), "python": platform.python_version()}
    print(f"Medição de {resumo['data']} · {resumo['sistema']} · {resumo['processadores']} processadores · Python {resumo['python']}")

    if not args.sem_preparar:
        print("A preparar os dados (demora alguns minutos)...", flush=True)
        contagens, n_gatilhos, versao_mysql, dur = preparar(args.versoes, args.execucoes, args.auditoria)
        print(f"MySQL {versao_mysql}; {n_gatilhos} gatilhos reativados; preparação em {dur:.0f} s")
        print("Linhas por tabela:", ", ".join(f"{k} {v}" for k, v in contagens.items()))
        resumo.update(mysql=versao_mysql, contagens=contagens)

    cx = ligar("gesrec_app", os.environ.get("GESREC_DB_PASSWORD", "Gesrec_App_2026"), autocommit=False)
    bd = BD(cx)
    resultados, ator = medicoes(bd, args.execucoes)
    print()
    print(f"{'Operação':52} {'mediana':>10} {'máximo':>10}")
    pior = 0.0
    for nome, mediana, maximo in resultados:
        pior = max(pior, maximo)
        print(f"{nome:52} {mediana * 1000:8.1f} ms {maximo * 1000:8.1f} ms")
    print(f"\nPior tempo entre as consultas: {pior * 1000:.1f} ms (limite do RNF01: {LIMITE_S * 1000:.0f} ms) -> "
          f"{'cumpre' if pior < LIMITE_S else 'NÃO cumpre'}")
    resumo["consultas"] = [{"nome": n, "mediana_ms": round(m * 1000, 1), "maximo_ms": round(x * 1000, 1)} for n, m, x in resultados]

    paginas = medir_paginas(args.execucoes)
    print()
    print(f"{'Página (perfil)':52} {'mediana':>10} {'máximo':>10}")
    pior_pagina = 0.0
    for nome, mediana, maximo in paginas:
        pior_pagina = max(pior_pagina, maximo)
        print(f"{nome:52} {mediana * 1000:8.1f} ms {maximo * 1000:8.1f} ms")
    print(f"\nPior tempo entre as páginas: {pior_pagina * 1000:.1f} ms (limite do RNF01: {LIMITE_S * 1000:.0f} ms) -> "
          f"{'cumpre' if pior_pagina < LIMITE_S else 'NÃO cumpre'}")
    resumo["paginas"] = [{"nome": n, "mediana_ms": round(m * 1000, 1), "maximo_ms": round(x * 1000, 1)} for n, m, x in paginas]

    gravar, regravar, submeter = medir_gravacao(bd, ator)
    print(f"\nRNF02: gravar 50 parâmetros {gravar * 1000:.0f} ms (primeira vez), {regravar * 1000:.0f} ms (substituir); "
          f"submeter {submeter * 1000:.0f} ms (limite {LIMITE_GUARDAR_S * 1000:.0f} ms) -> "
          f"{'cumpre' if max(gravar, regravar) < LIMITE_GUARDAR_S else 'NÃO cumpre'}")
    n, dur = exportacao_completa(bd)
    print(f"Exportação completa dos lotes (CSV, sem paginação): {n} linhas lidas em {dur:.2f} s")
    bd.fechar()
    resumo.update(gravar_50_ms=round(gravar * 1000), regravar_50_ms=round(regravar * 1000), submeter_ms=round(submeter * 1000),
                  exportacao={"linhas": n, "segundos": round(dur, 2)}, limite_rnf01_ms=int(LIMITE_S * 1000),
                  limite_rnf02_ms=int(LIMITE_GUARDAR_S * 1000), pior_consulta_ms=round(pior * 1000, 1),
                  pior_pagina_ms=round(pior_pagina * 1000, 1))
    if args.json:
        Path(args.json).write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
