"""Diagrama de classes e modelo de dados (ER) do GesRec, escritos em Graphviz a partir de uml_dot.

As posições são fixas (neato) para o desenho caber numa página e as ligações não se cruzarem sem necessidade.
"""
from uml_dot import CABECALHO, no_classe, tabela_er, rotulo, AZUL, TINTA, SUAVE

rotulo_html = rotulo

# ------------------------------------------------------------------ classes

POS_CLASSES = {
    "Utilizador": (11.4, 4.7), "Receita": (7.5, 8.6), "VersaoReceita": (7.5, 4.7), "Parametro": (2.7, 4.7),
    "ValorParametro": (4.9, 2.4), "Maquina": (7.5, 0.4), "Atribuicao": (10.3, 0.9), "Execucao": (14.3, 1.2),
    "RegistoAuditoria": (11.4, 8.5),
    "Perfil": (1.0, 8.9), "EstadoVersao": (3.1, 8.9), "EstadoMaquina": (1.0, 6.9), "EstadoExecucao": (3.3, 6.9),
    "m_vp": (4.9, 4.7), "m_at": (7.5, 2.2),
}


def dot_classes():
    d = ['digraph classes {\n  layout=neato; splines=true; overlap=true;\n', CABECALHO]

    def nc(ident, *args, **kw):
        d.append(no_classe(ident, *args, pos=POS_CLASSES[ident], **kw))

    nc("Utilizador", "Utilizador", [
        "- idUtilizador: inteiro", "- nome: texto", "- username: texto", "- email: texto", "- perfil: Perfil",
        "- ativo: booleano", "- tentativasFalhadas: inteiro", "- bloqueadoAte: data e hora [0..1]"], [
        "+ autenticar(palavraPasse)", "+ alterarPalavraPasse()", "+ alterarPerfil()", "+ desativar()"])
    nc("Receita", "Receita", [
        "- idReceita: inteiro", "- codigo: texto", "- nome: texto", "- produto: texto",
        "- descricao: texto [0..1]", "- ativo: booleano", "- criadaEm: data e hora"], [
        "+ novaVersao()", "+ desativar()", "+ historico()"])
    nc("VersaoReceita", "VersaoReceita", [
        "- idVersao: inteiro", "- numeroVersao: inteiro", "- estado: EstadoVersao", "- notas: texto [0..1]",
        "- criadaEm: data e hora", "- submetidaEm: data e hora [0..1]", "- decididaEm: data e hora [0..1]",
        "- comentarioDecisao: texto [0..1]", "- obsoletaEm: data e hora [0..1]", "- motivoObsolescencia: texto [0..1]"], [
        "+ definirParametro()", "+ submeter()", "+ aprovar()", "+ rejeitar(comentario)", "+ obsoletar(motivo)",
        "+ copiar()", "+ comparar(outra)"])
    nc("Parametro", "Parametro", [
        "- idParametro: inteiro", "- nome: texto", "- unidade: texto", "- limiteAbsMin: decimal [0..1]",
        "- limiteAbsMax: decimal [0..1]", "- ativo: booleano"], ["+ desativar()"])
    nc("ValorParametro", "ValorParametro", [
        "- valorNominal: decimal", "- valorMin: decimal", "- valorMax: decimal"], ["+ validar()"], fundo="#eef3dd")
    nc("Maquina", "Maquina", [
        "- idMaquina: inteiro", "- codigo: texto", "- designacao: texto", "- tipo: texto",
        "- localizacao: texto [0..1]", "- estado: EstadoMaquina"], [
        "+ colocarEmManutencao()", "+ desativar()", "+ receitaVigente()"])
    nc("Atribuicao", "Atribuicao", [
        "- idAtribuicao: inteiro", "- dataInicio: data e hora", "- dataFim: data e hora [0..1]"], [
        "+ revogar()", "+ vigente(): booleano"], fundo="#eef3dd")
    nc("Execucao", "Execucao", [
        "- idExecucao: inteiro", "- codigoLote: texto", "- inicio: data e hora", "- fim: data e hora [0..1]",
        "- estado: EstadoExecucao", "- quantidade: inteiro [0..1]", "- observacoes: texto [0..1]"], [
        "+ concluir(quantidade)", "+ interromper(motivo)"])
    nc("RegistoAuditoria", "RegistoAuditoria", [
        "- idAuditoria: inteiro", "- quando: data e hora", "- acao: texto", "- entidade: texto",
        "- idEntidade: inteiro [0..1]", "- detalhe: texto [0..1]"], estereotipo="só de inserção")
    nc("Perfil", "Perfil", ["OPERADOR", "TECNICO", "APROVADOR", "ADMIN"], estereotipo="enumeração", fundo="#f2f2f2")
    nc("EstadoVersao", "EstadoVersao", ["RASCUNHO", "EM_REVISAO", "APROVADA", "REJEITADA", "OBSOLETA"], estereotipo="enumeração", fundo="#f2f2f2")
    nc("EstadoMaquina", "EstadoMaquina", ["ATIVA", "EM_MANUTENCAO", "INATIVA"], estereotipo="enumeração", fundo="#f2f2f2")
    nc("EstadoExecucao", "EstadoExecucao", ["EM_CURSO", "CONCLUIDA", "INTERROMPIDA"], estereotipo="enumeração", fundo="#f2f2f2")

    # pontos de ligação das classes de associação (sem tamanho, só para unir a linha à classe)
    for m in ("m_vp", "m_at"):
        x, y = POS_CLASSES[m]
        d.append(f'  {m} [pos="{x},{y}!", shape=point, width=0.07, label=""];\n')

    def assoc(a, b, tail="", head="", texto="", dist=1.6):
        r = f', label={rotulo_html(texto)}' if texto else ""
        d.append(f'  {a} -> {b} [dir=none, taillabel="{tail}", headlabel="{head}", labeldistance={dist}{r}];\n')

    d.append('  Receita -> VersaoReceita [dir=both, arrowtail=diamond, arrowhead=none, taillabel="1", headlabel="1..*", labeldistance=1.9, labelangle=40];\n')
    d.append('  Utilizador:attrs:w -> VersaoReceita:attrs:e [dir=none, taillabel="1", headlabel="*", labeldistance=2.2, label=' + rotulo_html("criador") + '];\n')
    d.append('  Utilizador:ops:w -> VersaoReceita:ops:e [dir=none, taillabel="0..1", headlabel="*", labeldistance=2.2, label=' + rotulo_html("aprovador") + '];\n')
    d.append('  VersaoReceita -> m_vp [dir=none, taillabel="*", labeldistance=2.2];\n')
    d.append('  m_vp -> Parametro [dir=none, headlabel="*", labeldistance=2.2];\n')
    d.append('  m_vp -> ValorParametro [dir=none, style=dashed];\n')
    d.append('  Maquina -> m_at [dir=none, taillabel="*", labeldistance=2.0];\n')
    d.append('  m_at -> VersaoReceita [dir=none, headlabel="*", labeldistance=2.0];\n')
    d.append('  m_at -> Atribuicao [dir=none, style=dashed];\n')
    assoc("Atribuicao", "Execucao", "1", "*")
    assoc("Utilizador", "Atribuicao", "1", "*", "atribuidor")
    assoc("Utilizador", "Execucao", "1", "*", "operador")
    assoc("Utilizador", "RegistoAuditoria", "0..1", "*", "autor", dist=2.7)
    d.append("}\n")
    return "".join(d)


# ----------------------------------------------------------------------- ER

TABELAS = {
    "utilizador": [("id_utilizador", "INT", "PK"), ("nome", "VARCHAR(100)", ""), ("username", "VARCHAR(30)", "UQ"),
                   ("email", "VARCHAR(120)", "UQ"), ("password_hash", "VARCHAR(255)", ""),
                   ("perfil", "ENUM", ""), ("ativo", "BOOLEAN", ""), ("tentativas_falhadas", "TINYINT", ""),
                   ("bloqueado_ate", "DATETIME", ""), ("criado_em", "DATETIME", "")],
    "maquina": [("id_maquina", "INT", "PK"), ("codigo", "VARCHAR(20)", "UQ"), ("designacao", "VARCHAR(100)", ""),
                ("tipo", "VARCHAR(50)", ""), ("localizacao", "VARCHAR(80)", ""), ("estado", "ENUM", "")],
    "parametro": [("id_parametro", "INT", "PK"), ("nome", "VARCHAR(60)", "UQ"), ("unidade", "VARCHAR(15)", ""),
                  ("limite_abs_min", "DECIMAL(12,3)", ""), ("limite_abs_max", "DECIMAL(12,3)", ""), ("ativo", "BOOLEAN", "")],
    "receita": [("id_receita", "INT", "PK"), ("codigo", "VARCHAR(20)", "UQ"), ("nome", "VARCHAR(100)", ""),
                ("produto", "VARCHAR(100)", ""), ("descricao", "VARCHAR(300)", ""), ("ativo", "BOOLEAN", ""),
                ("criada_em", "DATETIME", "")],
    "versao_receita": [("id_versao", "INT", "PK"), ("id_receita", "INT", "FK"), ("numero_versao", "SMALLINT", "UQ*"),
                       ("estado", "ENUM", ""), ("notas", "VARCHAR(300)", ""), ("id_criador", "INT", "FK"),
                       ("criada_em", "DATETIME", ""), ("submetida_em", "DATETIME", ""), ("id_aprovador", "INT", "FK"),
                       ("decidida_em", "DATETIME", ""), ("comentario_decisao", "VARCHAR(300)", ""),
                       ("obsoleta_em", "DATETIME", ""), ("motivo_obsolescencia", "VARCHAR(300)", "")],
    "versao_parametro": [("id_versao", "INT", "PK+FK"), ("id_parametro", "INT", "PK+FK"),
                         ("valor_nominal", "DECIMAL(12,3)", ""), ("valor_min", "DECIMAL(12,3)", ""),
                         ("valor_max", "DECIMAL(12,3)", "")],
    "atribuicao": [("id_atribuicao", "INT", "PK"), ("id_maquina", "INT", "FK"), ("id_versao", "INT", "FK"),
                   ("id_atribuidor", "INT", "FK"), ("data_inicio", "DATETIME", ""), ("data_fim", "DATETIME", "")],
    "execucao": [("id_execucao", "INT", "PK"), ("codigo_lote", "VARCHAR(30)", "UQ"), ("id_atribuicao", "INT", "FK"),
                 ("id_operador", "INT", "FK"), ("inicio", "DATETIME", ""), ("fim", "DATETIME", ""),
                 ("estado", "ENUM", ""), ("quantidade", "INT", ""), ("observacoes", "VARCHAR(300)", "")],
    "auditoria": [("id_auditoria", "BIGINT", "PK"), ("quando", "DATETIME", ""), ("id_utilizador", "INT", "FK"),
                  ("acao", "VARCHAR(30)", ""), ("entidade", "VARCHAR(30)", ""), ("id_entidade", "INT", ""),
                  ("detalhe", "VARCHAR(500)", "")],
}

POS_ER = {
    "utilizador": (11.6, 5.6), "versao_receita": (6.5, 5.5), "receita": (6.5, 9.7), "parametro": (2.0, 8.9),
    "versao_parametro": (2.0, 5.6), "atribuicao": (8.9, 1.6), "maquina": (4.1, 1.6), "execucao": (14.0, 1.2),
    "auditoria": (11.6, 9.8),
}
# (filho, coluna da chave estrangeira, pai, rótulo, opcional)
LIGACOES_ER = [
    ("versao_receita", "id_receita", "receita", "id_receita", False),
    ("versao_receita", "id_criador", "utilizador", "id_criador", False),
    ("versao_receita", "id_aprovador", "utilizador", "id_aprovador", True),
    ("versao_parametro", "id_versao", "versao_receita", "id_versao", False),
    ("versao_parametro", "id_parametro", "parametro", "id_parametro", False),
    ("atribuicao", "id_versao", "versao_receita", "id_versao", False),
    ("atribuicao", "id_maquina", "maquina", "id_maquina", False),
    ("atribuicao", "id_atribuidor", "utilizador", "id_atribuidor", False),
    ("execucao", "id_atribuicao", "atribuicao", "id_atribuicao", False),
    ("execucao", "id_operador", "utilizador", "id_operador", False),
    ("auditoria", "id_utilizador", "utilizador", "id_utilizador", True),
]
JUNCAO = {"versao_parametro", "atribuicao"}
# ligações que saem da própria coluna da chave estrangeira: (filho, coluna) -> (lado no filho, lado no pai, coluna no pai)
PORTAS_ER = {
    ("versao_receita", "id_criador"): ("e", "w", "id_utilizador"),
    ("versao_receita", "id_aprovador"): ("e", "w", "id_utilizador"),
    ("versao_parametro", "id_versao"): ("e", "w", "id_versao"),
    ("atribuicao", "id_maquina"): ("w", "e", "id_maquina"),
    ("execucao", "id_atribuicao"): ("w", "e", "id_atribuicao"),
}


def _porta(tabela, coluna, lado):
    """Porta na margem esquerda (w) ou direita (e) da tabela, à altura da coluna."""
    return f"{tabela}:{lado}_{coluna}:{lado}"


def dot_er():
    d = ['digraph er {\n  layout=neato; splines=true; overlap=true;\n', CABECALHO]
    for nome, colunas in TABELAS.items():
        x, y = POS_ER[nome]
        fundo = "#eef3dd" if nome in JUNCAO else "#e6edfa"
        d.append(f'  {nome} [pos="{x},{y}!", label={tabela_er(nome, colunas, fundo=fundo)}];\n')
    for filho, rotulo, pai, _, opcional in LIGACOES_ER:
        pai_fim = "teeodot" if opcional else "teetee"
        origem, destino, texto = filho, pai, f", label={rotulo_html(rotulo)}"
        if (filho, rotulo) in PORTAS_ER:
            # a linha sai da própria linha da coluna, por isso dispensa o rótulo
            lado_f, lado_p, col_p = PORTAS_ER[(filho, rotulo)]
            origem, destino, texto = _porta(filho, rotulo, lado_f), _porta(pai, col_p, lado_p), ""
        d.append(f'  {origem} -> {destino} [dir=both, arrowtail=crowodot, arrowhead={pai_fim}{texto}, arrowsize=1.1];\n')
    d.append(f'  label=<<FONT POINT-SIZE="11" COLOR="{SUAVE}">UQ* = chave única composta (id_receita, numero_versao)</FONT>>; labelloc=b; labeljust=l;\n')
    d.append("}\n")
    return "".join(d)


# ------------------------------------------------------------------- estados

_ESTADO = f'shape=box, style="rounded,filled", fillcolor="#e6edfa", color="{AZUL}", fontsize=14, margin="0.28,0.14"'
_FINAL = f'shape=doublecircle, style=filled, fillcolor="{TINTA}", color="{TINTA}", width=0.17, fixedsize=true, label=""'
_INICIO = f'shape=circle, style=filled, fillcolor="{TINTA}", color="{TINTA}", width=0.22, fixedsize=true, label=""'


def _t(a, b, texto, extra=""):
    return f'  {a} -> {b} [label={rotulo_html(texto, tam=12, cor=TINTA)}{extra}];\n'


def dot_estados_versao():
    d = ['digraph versao {\n  rankdir=TB; nodesep=1.5; ranksep=0.6; splines=true;\n', CABECALHO]
    d.append(f'  ini [{_INICIO}];\n  f1 [{_FINAL}];\n  f2 [{_FINAL}];\n')
    d.append(f'  rascunho [{_ESTADO}, label="Rascunho"];\n  revisao [{_ESTADO}, label="Em revisão"];\n')
    d.append(f'  aprovada [{_ESTADO}, label="Aprovada"];\n  rejeitada [{_ESTADO}, label="Rejeitada"];\n  obsoleta [{_ESTADO}, label="Obsoleta"];\n')
    d.append(_t("ini", "rascunho", "criar versão\n(nova ou copiada de outra)"))
    d.append(_t("rascunho", "rascunho", "editar os valores (RN02)", ", tailport=e, headport=e"))
    d.append(_t("rascunho", "revisao", "submeter\n[pelo menos 1 parâmetro] (RN06)"))
    d.append(_t("revisao", "aprovada", "aprovar\n[aprovador ≠ criador] (RN04)"))
    d.append(_t("revisao", "rejeitada", "rejeitar\n[com comentário] (RN05)"))
    d.append(_t("aprovada", "obsoleta", "obsoletar [com motivo] (RN05)\n/ termina as atribuições abertas (RN11)"))
    d.append('  rejeitada -> f1;\n  obsoleta -> f2;\n')
    d.append("}\n")
    return "".join(d)


def dot_estados_lote_atribuicao():
    d = ['digraph lote {\n  rankdir=TB; nodesep=1.1; ranksep=0.8; splines=true; compound=true;\n', CABECALHO]
    d.append(f'  subgraph cluster_lote {{ label=<<B>Lote (execução)</B>>; labeljust=l; fontsize=14; color="#9aa5ae"; style="rounded,dashed"; margin=18;\n')
    d.append(f'    ini1 [{_INICIO}];\n    f1 [{_FINAL}];\n    f2 [{_FINAL}];\n')
    d.append(f'    curso [{_ESTADO}, label="Em curso"];\n    concluida [{_ESTADO}, label="Concluída"];\n    interrompida [{_ESTADO}, label="Interrompida"];\n  }}\n')
    d.append(f'  subgraph cluster_atrib {{ label=<<B>Atribuição</B>>; labeljust=l; fontsize=14; color="#9aa5ae"; style="rounded,dashed"; margin=18;\n')
    d.append(f'    ini2 [{_INICIO}];\n    f3 [{_FINAL}];\n')
    d.append(f'    vigente [{_ESTADO}, label="Vigente\\n(sem data de fim)"];\n    terminada [{_ESTADO}, label="Terminada\\n(com data de fim)"];\n  }}\n')
    d.append(_t("ini1", "curso", "iniciar lote\n[atribuição vigente, máquina ativa,\nnenhum outro lote em curso] (RN12)"))
    d.append(_t("curso", "concluida", "concluir\n[quantidade indicada]"))
    d.append(_t("curso", "interrompida", "interromper\n[motivo indicado]"))
    d.append('  concluida -> f1;\n  interrompida -> f2;\n')
    d.append(_t("ini2", "vigente", "atribuir [versão aprovada, máquina ativa,\nsem outra aberta da mesma receita]\n(RN09, RN10)"))
    d.append(_t("vigente", "terminada", "revogar\nou obsoletar a versão (RN11)"))
    d.append('  terminada -> f3;\n')
    d.append("}\n")
    return "".join(d)
