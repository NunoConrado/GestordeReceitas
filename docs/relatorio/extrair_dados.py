"""Recolhe do próprio projeto os dados que o relatório usa e guarda-os em docs/relatorio/dados/*.json.

Assim as tabelas do relatório (dicionário de dados, testes, classes, wireframes, histórico do Git) vêm do
código e não de texto escrito à mão, e o gerador do relatório (gerar_relatorio.js) não precisa de MySQL.

Uso (na raiz do projeto, com as variáveis de ambiente GESREC_ADMIN_* dos testes):
    python docs/relatorio/extrair_dados.py            # classes, base de dados, SQL, testes, wireframes, métricas
    python docs/relatorio/extrair_dados.py --git      # só o histórico do Git (correr depois das integrações)
    python docs/relatorio/extrair_dados.py --testes   # corre todos os testes e guarda o resultado (cerca de 1 minuto)
"""
import ast
import html
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SAIDA = Path(__file__).resolve().parent / "dados"
SAIDA.mkdir(exist_ok=True)
sys.path.insert(0, str(RAIZ / "db"))
sys.path.insert(0, str(RAIZ / "docs" / "diagramas"))


def guardar(nome, dados):
    (SAIDA / f"{nome}.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {nome}.json")


# ------------------------------------------------------------------ classes (as mesmas do diagrama)

def classes():
    import modelo_dot
    capturadas = []

    def falso(ident, nome, atributos, operacoes=(), pos=None, **kw):
        capturadas.append({"id": ident, "nome": nome, "atributos": list(atributos), "operacoes": list(operacoes),
                           "estereotipo": kw.get("estereotipo"), "associacao": kw.get("fundo") == "#eef3dd"})
        return ""

    modelo_dot.no_classe = falso
    modelo_dot.dot_classes()
    guardar("classes", capturadas)


# ------------------------------------------------------------------ base de dados

def base_de_dados():
    import carregar_bd
    nome = "gesrec_doc"
    carregar_bd.carregar(nome)
    cx = carregar_bd.ligar(database=nome, cursorclass=__import__("pymysql").cursors.DictCursor)

    def q(sql, *p):
        with cx.cursor() as cur:
            cur.execute(sql, p)
            return cur.fetchall()

    tabelas = {}
    for t in q("SELECT table_name AS n FROM information_schema.tables WHERE table_schema=%s AND table_type='BASE TABLE' ORDER BY table_name", nome):
        tabelas[t["n"]] = {"colunas": [], "chaves": [], "checks": [], "indices": []}
    for c in q("SELECT table_name t, column_name n, column_type tipo, is_nullable nulo, column_default def_, extra extra, column_key chave "
               "FROM information_schema.columns WHERE table_schema=%s ORDER BY table_name, ordinal_position", nome):
        if c["t"] in tabelas:
            tabelas[c["t"]]["colunas"].append({"nome": c["n"], "tipo": c["tipo"], "nulo": c["nulo"] == "YES", "omissao": c["def_"],
                                               "extra": c["extra"], "chave": c["chave"]})
    for k in q("SELECT k.table_name t, k.constraint_name n, k.column_name c, k.referenced_table_name rt, k.referenced_column_name rc, "
               "tc.constraint_type tipo, r.delete_rule dr, r.update_rule ur "
               "FROM information_schema.key_column_usage k "
               "JOIN information_schema.table_constraints tc ON tc.constraint_schema=k.constraint_schema AND tc.table_name=k.table_name AND tc.constraint_name=k.constraint_name "
               "LEFT JOIN information_schema.referential_constraints r ON r.constraint_schema=k.constraint_schema AND r.constraint_name=k.constraint_name AND r.table_name=k.table_name "
               "WHERE k.table_schema=%s ORDER BY k.table_name, k.constraint_name, k.ordinal_position", nome):
        tabelas[k["t"]]["chaves"].append({"nome": k["n"], "coluna": k["c"], "tipo": k["tipo"], "ref_tabela": k["rt"], "ref_coluna": k["rc"],
                                          "ao_apagar": k["dr"], "ao_atualizar": k["ur"]})
    for c in q("SELECT tc.table_name t, c.constraint_name n, c.check_clause cl FROM information_schema.check_constraints c "
               "JOIN information_schema.table_constraints tc ON tc.constraint_schema=c.constraint_schema AND tc.constraint_name=c.constraint_name "
               "WHERE c.constraint_schema=%s AND tc.constraint_type='CHECK' ORDER BY tc.table_name, c.constraint_name", nome):
        tabelas[c["t"]]["checks"].append({"nome": c["n"], "clausula": c["cl"]})
    for i in q("SELECT table_name t, index_name n, non_unique nu, GROUP_CONCAT(column_name ORDER BY seq_in_index) cols "
               "FROM information_schema.statistics WHERE table_schema=%s GROUP BY table_name, index_name, non_unique ORDER BY table_name, index_name", nome):
        tabelas[i["t"]]["indices"].append({"nome": i["n"], "unico": not i["nu"], "colunas": i["cols"].split(",")})
    gatilhos = [{"nome": g["n"], "tabela": g["t"], "momento": g["m"], "evento": g["e"]} for g in q(
        "SELECT trigger_name n, event_object_table t, action_timing m, event_manipulation e FROM information_schema.triggers "
        "WHERE trigger_schema=%s ORDER BY event_object_table, trigger_name", nome)]
    vistas = [{"nome": v["n"], "colunas": v["c"].split(",")} for v in q(
        "SELECT t.table_name n, GROUP_CONCAT(c.column_name ORDER BY c.ordinal_position) c FROM information_schema.tables t "
        "JOIN information_schema.columns c ON c.table_schema=t.table_schema AND c.table_name=t.table_name "
        "WHERE t.table_schema=%s AND t.table_type='VIEW' GROUP BY t.table_name ORDER BY t.table_name", nome)]
    contagens = {t: q(f"SELECT COUNT(*) n FROM `{t}`")[0]["n"] for t in tabelas}
    versao = q("SELECT @@version v")[0]["v"]
    with cx.cursor() as cur:
        cur.execute(f"DROP DATABASE {nome}")
    cx.close()
    guardar("bd", {"tabelas": tabelas, "gatilhos": gatilhos, "vistas": vistas, "contagens_exemplo": contagens, "mysql": versao})


# ------------------------------------------------------------------ consultas e testes do script SQL

def sql():
    linhas = (RAIZ / "db" / "gesrec_schema.sql").read_text(encoding="utf-8").splitlines()
    consultas, testes, i = [], [], 0
    while i < len(linhas):
        m = re.match(r"-- (Q\d) \((UC\d+)\): (.*)", linhas[i])
        t = re.match(r"-- (T\d) \((RN\d+)\): (.*)", linhas[i])
        if m:
            corpo, i = [], i + 1
            while i < len(linhas) and linhas[i].strip() and not linhas[i].startswith("-- "):
                corpo.append(linhas[i])
                i += 1
            consultas.append({"id": m[1], "uc": m[2], "titulo": m[3], "sql": "\n".join(corpo)})
        elif t:
            cmd, esperado, i = [], "", i + 1
            while i < len(linhas) and linhas[i].startswith("--   "):
                texto = linhas[i][5:]
                if texto.startswith("Esperado:"):
                    esperado = texto[len("Esperado:"):].strip()
                else:
                    cmd.append(texto)
                i += 1
            testes.append({"id": t[1], "rn": t[2], "titulo": t[3], "sql": "\n".join(cmd), "esperado": esperado})
        else:
            i += 1
    grants = []
    for l in linhas:
        g = re.match(r"GRANT (.+?)\s+ON gesrec\.(\w+)\s+TO", l)
        if g:
            grants.append({"tabela": g[2], "privilegios": [p.strip() for p in g[1].split(",")]})
    assert len(consultas) == 8 and len(testes) == 8 and len(grants) == 12, (len(consultas), len(testes), len(grants))
    guardar("sql", {"consultas": consultas, "testes": testes, "grants": grants, "linhas_script": len(linhas)})


def executar_sql():
    """Corre as consultas Q1 a Q8 e os testes T1 a T8 do script numa base de dados temporária e guarda o que devolvem."""
    import datetime
    import decimal

    import carregar_bd
    import pymysql
    nome = "gesrec_doc"
    carregar_bd.carregar(nome)
    cx = carregar_bd.ligar(database=nome)
    dados = json.loads((SAIDA / "sql.json").read_text(encoding="utf-8"))

    def fmt(v):
        if v is None:
            return None
        if isinstance(v, decimal.Decimal):
            s = format(v.normalize(), "f")
            return s.replace(".", ",")
        if isinstance(v, datetime.datetime):
            return v.strftime("%d/%m/%Y %H:%M")
        return str(v)

    consultas, testes = [], []
    for q in dados["consultas"]:
        with cx.cursor() as cur:
            cur.execute(q["sql"])
            colunas = [d[0] for d in cur.description]
            linhas = cur.fetchall()
        consultas.append({"id": q["id"], "colunas": colunas, "n_linhas": len(linhas), "linhas": [[fmt(v) for v in l] for l in linhas[:12]]})
    for t in dados["testes"]:
        cx.begin()
        try:
            with cx.cursor() as cur:
                cur.execute(t["sql"])
            msg = None
        except pymysql.err.MySQLError as e:
            msg = e.args[1] if len(e.args) > 1 else str(e)
        finally:
            cx.rollback()
        testes.append({"id": t["id"], "mensagem": msg, "coincide": msg is not None and msg.strip() == t["esperado"].strip()})
    def tab(sql):
        with cx.cursor() as cur:
            cur.execute(sql)
            cols = [d[0] for d in cur.description]
            return {"colunas": cols, "linhas": [[fmt(v) for v in l] for l in cur.fetchall()]}

    exemplo = {
        "utilizadores": tab("SELECT nome, username, perfil FROM utilizador ORDER BY id_utilizador"),
        "maquinas": tab("SELECT codigo, designacao, estado FROM maquina ORDER BY id_maquina"),
        "versoes": tab("SELECT r.codigo AS receita, v.numero_versao AS versao, v.estado, uc.nome AS criador, ua.nome AS aprovador "
                       "FROM versao_receita v JOIN receita r ON r.id_receita = v.id_receita "
                       "JOIN utilizador uc ON uc.id_utilizador = v.id_criador "
                       "LEFT JOIN utilizador ua ON ua.id_utilizador = v.id_aprovador ORDER BY r.codigo, v.numero_versao"),
        "lotes": tab("SELECT e.codigo_lote AS lote, m.codigo AS maquina, r.codigo AS receita, v.numero_versao AS versao, e.estado, e.quantidade "
                     "FROM execucao e JOIN atribuicao a ON a.id_atribuicao = e.id_atribuicao "
                     "JOIN maquina m ON m.id_maquina = a.id_maquina JOIN versao_receita v ON v.id_versao = a.id_versao "
                     "JOIN receita r ON r.id_receita = v.id_receita ORDER BY e.inicio"),
    }
    with cx.cursor() as cur:
        cur.execute(f"DROP DATABASE {nome}")
    cx.close()
    assert all(x["coincide"] for x in testes), [x for x in testes if not x["coincide"]]
    guardar("execucao_sql", {"consultas": consultas, "testes": testes, "exemplo": exemplo,
                             "executado_em": datetime.datetime.now().strftime("%d/%m/%Y %H:%M")})


# ------------------------------------------------------------------ testes automáticos

def testes():
    import os
    env = dict(os.environ)
    saida = subprocess.run([sys.executable, "-m", "pytest", "tests", "--collect-only", "-q", "-p", "no:logging"], cwd=RAIZ, env=env,
                           capture_output=True, text=True, check=True).stdout
    nos = [l.strip() for l in saida.splitlines() if "::" in l]
    por_ficheiro = {}
    for n in nos:
        ficheiro, funcao = n.split("::", 1)
        base = re.sub(r"\[.*\]$", "", funcao)
        por_ficheiro.setdefault(ficheiro, {}).setdefault(base, 0)
        por_ficheiro[ficheiro][base] += 1
    resultado = {}
    for ficheiro, funcoes in por_ficheiro.items():
        arvore = ast.parse((RAIZ / ficheiro).read_text(encoding="utf-8"))
        doc_modulo = ast.get_docstring(arvore) or ""
        docs = {f.name: (ast.get_docstring(f) or "").split("\n")[0] for f in ast.walk(arvore) if isinstance(f, ast.FunctionDef)}
        resultado[Path(ficheiro).name] = {
            "total": sum(funcoes.values()), "funcoes": [{"nome": f, "casos": c, "doc": docs.get(f, "")} for f, c in funcoes.items()],
            "doc_modulo": doc_modulo}
    assert sum(v["total"] for v in resultado.values()) == len(nos)
    guardar("testes", {"total": len(nos), "ficheiros": resultado})


# ------------------------------------------------------------------ wireframes

def wireframes():
    ecras = []
    for f in sorted((RAIZ / "docs" / "mockups" / "ecras").glob("*.html")):
        t = f.read_text(encoding="utf-8")
        titulo = html.unescape(re.search(r"<h1>(.*?)</h1>", t, re.S)[1])
        meta = re.findall(r'<p class="meta">(.*?)</p>', t, re.S)
        ucs = re.search(r"Casos de uso:</b>\s*([^·<]*)", meta[0])
        reqs = re.search(r"Requisitos:</b>\s*([^·<]*)", meta[0])
        rns = re.search(r"Regras de negócio:</b>\s*([^·<]*)", meta[0])
        notas = [html.unescape(re.sub(r"<[^>]+>", "", n)) for n in re.findall(r'<li><i class="n[^"]*">\d+</i><span>(.*?)</span></li>', t, re.S)]
        ecras.append({"ficheiro": f.stem, "titulo": titulo, "ucs": (ucs[1].strip() if ucs else ""), "requisitos": (reqs[1].strip() if reqs else ""),
                      "regras": (rns[1].strip() if rns else ""), "resumo": html.unescape(re.sub(r"<[^>]+>", "", meta[1])) if len(meta) > 1 else "",
                      "notas": notas})
    guardar("wireframes", ecras)


# ------------------------------------------------------------------ dimensão do código

def metricas():
    def linhas(padroes, raiz=RAIZ):
        total = 0
        for p in padroes:
            for f in raiz.glob(p):
                if f.is_file() and "__pycache__" not in f.parts:
                    total += len(f.read_text(encoding="utf-8", errors="ignore").splitlines())
        return total
    m = {
        "python_aplicacao": linhas(["gesrec/**/*.py"]), "modelos_html": linhas(["gesrec/templates/**/*.html"]),
        "css": linhas(["gesrec/static/**/*.css"]), "javascript": linhas(["gesrec/static/**/*.js"]),
        "sql": linhas(["db/gesrec_schema.sql"]), "python_testes": linhas(["tests/*.py"]),
        "scripts_e_ferramentas": linhas(["scripts/*.py", "db/*.py", "docs/diagramas/*.py", "docs/mockups/*.py"]),
    }
    guardar("metricas", m)


def executar_testes():
    """Corre a bateria completa de testes e guarda o resultado real (para o capítulo de testes do relatório)."""
    import datetime
    import importlib.metadata as md
    import platform
    import tempfile
    import xml.etree.ElementTree as ET

    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "resultado.xml"
        inicio = datetime.datetime.now()
        proc = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:logging", f"--junitxml={xml}"],
                              cwd=RAIZ, capture_output=True, text=True)
        resumo = [l for l in proc.stdout.splitlines() if " passed" in l or " failed" in l or " error" in l]
        raiz = ET.parse(xml).getroot()
    ficheiros = {}
    for caso in raiz.iter("testcase"):
        nome = caso.get("classname", "").split(".")[-1] + ".py"
        f = ficheiros.setdefault(nome, {"total": 0, "falharam": 0, "ignorados": 0, "segundos": 0.0})
        f["total"] += 1
        f["segundos"] += float(caso.get("time") or 0)
        if caso.find("failure") is not None or caso.find("error") is not None:
            f["falharam"] += 1
        if caso.find("skipped") is not None:
            f["ignorados"] += 1
    for f in ficheiros.values():
        f["segundos"] = round(f["segundos"], 1)
    suite = raiz if raiz.tag == "testsuite" else raiz.find("testsuite")
    segundos = round(float(suite.get("time") or 0), 1)
    total = sum(f["total"] for f in ficheiros.values())
    falharam = sum(f["falharam"] for f in ficheiros.values())
    ignorados = sum(f["ignorados"] for f in ficheiros.values())
    versao = lambda pacote: md.version(pacote)
    guardar("execucao_testes", {
        "executado_em": inicio.strftime("%d/%m/%Y %H:%M"), "resumo": resumo[-1].strip(" =") if resumo else "",
        "codigo_de_saida": proc.returncode, "total": total, "passaram": total - falharam - ignorados,
        "falharam": falharam, "ignorados": ignorados, "segundos": segundos,
        "ficheiros": dict(sorted(ficheiros.items())),
        "ambiente": {"python": platform.python_version(), "sistema": platform.platform(), "pytest": versao("pytest"), "flask": versao("Flask"),
                     "pymysql": versao("PyMySQL"), "bcrypt": versao("bcrypt"), "reportlab": versao("reportlab"), "playwright": versao("playwright")},
    })
    if proc.returncode != 0:
        print(proc.stdout[-3000:])
        raise SystemExit("Há testes a falhar: o resultado ficou guardado, mas convém corrigir antes de gerar o relatório.")


def limpar_grafico(linhas, ramos):
    """Tira do gráfico o que depende de onde o repositório foi clonado: a marca de clone parcial e os ramos remotos."""
    def conhecido(x):
        return x == "grafted" or x.startswith(("HEAD", "tag: ", "origin/")) or x in ramos
    saida = []
    for linha in linhas:
        m = re.match(r"^([^0-9a-f]*)([0-9a-f]{7}) \(([^)]*)\) (.*)$", linha)
        if m:
            itens = [x.strip() for x in m.group(3).split(",")]
            if all(conhecido(x) for x in itens):
                manter = [x for x in itens if x != "grafted" and not x.startswith("origin/")]
                linha = f"{m.group(1)}{m.group(2)} " + (f"({', '.join(manter)}) " if manter else "") + m.group(4)
        saida.append(linha)
    return saida


def git():
    def correr(*args):
        return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    commits = []
    for l in correr("log", "--all", "--date=format:%d/%m/%Y %H:%M", "--format=%h\x1f%ad\x1f%an\x1f%P\x1f%D\x1f%s").splitlines():
        h, d, a, pais, refs, s = l.split("\x1f")
        commits.append({"hash": h, "data": d, "autor": a, "pais": pais.split(), "refs": [r.strip() for r in refs.split(",") if r.strip()], "assunto": s})
    ramos = [r.strip().lstrip("* ") for r in correr("branch", "--format=%(refname:short)").splitlines()]
    etiquetas = []
    for linha in correr("for-each-ref", "refs/tags", "--format=%(refname:short)\x1f%(objecttype)\x1f%(*objectname:short)\x1f%(objectname:short)\x1f%(contents:subject)").splitlines():
        n, tipo, alvo, obj, assunto = linha.split("\x1f")
        etiquetas.append({"nome": n, "tipo": tipo, "commit": alvo or obj, "mensagem": assunto})
    grafico = limpar_grafico(correr("log", "--all", "--graph", "--oneline", "--decorate", "--no-color").splitlines(), ramos)
    guardar("git", {"commits": commits, "ramos": ramos, "etiquetas": etiquetas, "grafico": grafico,
                    "ficheiros_seguidos": len(correr("ls-files").splitlines())})


if __name__ == "__main__":
    if "--git" in sys.argv:
        git()
    elif "--testes" in sys.argv:
        executar_testes()
    else:
        print("A recolher os dados do relatório...")
        classes()
        base_de_dados()
        sql()
        executar_sql()
        testes()
        wireframes()
        metricas()
        git()
