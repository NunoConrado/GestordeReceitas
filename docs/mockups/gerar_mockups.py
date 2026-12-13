"""Gera os mockups da GesRec: uma página HTML por ecrã, a galeria (index.html) e os PNG.

Uso:  python docs/mockups/gerar_mockups.py          (escreve os HTML e os PNG)
      python docs/mockups/gerar_mockups.py --sem-png (só os HTML)

Os mockups são wireframes de baixa fidelidade, com os dados de exemplo da base de dados. Cada ecrã tem anotações numeradas
(círculos laranja) e uma legenda que liga cada elemento aos requisitos (RF, RI, RS) e às regras de negócio (RN)
do relatório. O PNG de cada ecrã vai para docs/mockups/png e entra no relatório.
"""
import os
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CHROME = os.environ.get("CHROME_PATH", "/usr/bin/google-chrome")


# ------------------------------------------------------------------ peças de desenho

def n(i, mod=""):
    return f'<i class="n {mod}">{i}</i>'


def n_fora(i):
    return f'<i class="n fora">{i}</i>'


def bloco(classe, interior, i=None, tag="div"):
    rel = " rel" if i else ""
    return f'<{tag} class="{classe}{rel}">{n(i) if i else ""}{interior}</{tag}>'


def botao(texto, tipo="", i=None):
    return bloco(f"btn {tipo}".strip(), texto, i, "span")


def selo(texto, cor="cinza", i=None):
    return bloco(f"selo {cor}", texto, i, "span")


def campo(rotulo, valor="", classe="", i=None, ajuda="", erro=""):
    cheio = " cheia" if valor else ""
    err = f'<p class="msg-erro">{erro}</p>' if erro else ""
    aj = f'<p class="ajuda">{ajuda}</p>' if ajuda else ""
    return (f'<div class="campo rel">{n(i) if i else ""}<label>{rotulo}</label>'
            f'<div class="entrada{cheio} {classe}">{valor or "&nbsp;"}</div>{err}{aj}</div>')


def faixa(grande=False):
    return f'<span class="faixa{" grande" if grande else ""}"></span>'


def topo(menu, ativo, nome, perfil, i=None):
    itens = "".join(f'<span class="{"ativo" if m == ativo else ""}">{m}</span>' for m in menu)
    return (f'<div class="topo"><div class="logo"><b></b>GesRec</div>'
            f'<div class="menu rel">{n(i) if i else ""}{itens}</div>'
            f'<div class="quem"><u>{nome}</u> &nbsp;|&nbsp; {perfil} &nbsp;|&nbsp; <u>Sair</u></div></div>')


def tabela(cabecalho, linhas, classes=None, i=None, titulo=None):
    th = "".join(f"<th>{c}</th>" for c in cabecalho)
    corpo = ""
    for k, linha in enumerate(linhas):
        cl = f' class="{classes[k]}"' if classes and classes[k] else ""
        corpo += f"<tr{cl}>" + "".join(f"<td>{c}</td>" for c in linha) + "</tr>"
    t = f'<h3>{titulo}</h3>' if titulo else ""
    return bloco("caixa-tab", f'{t}<table class="tab"><thead><tr>{th}</tr></thead><tbody>{corpo}</tbody></table>', i)


def paginacao(total, i=None, paginas=2):
    paginas_html = '<span class="atual">1</span>' + "".join(f"<span>{k}</span>" for k in range(2, paginas + 1))
    return bloco("pag", f'{paginas_html}<span class="total">{total}</span>', i)


TOPO_TEC = ("Início", "Receitas", "Atribuições", "Máquinas", "Parâmetros")
TOPO_APR = ("Início", "Aprovações", "Receitas", "Lotes", "Auditoria")
TOPO_OP = ("Início", "Receita da máquina", "Os meus lotes")
TOPO_ADM = ("Início", "Utilizadores", "Máquinas", "Lotes", "Auditoria")
TEC = ("Rui Moreira", "Técnico de Processo")
APR = ("Carlos Pinto", "Aprovador (Qualidade)")
OPE = ("Tiago Costa", "Operador")
ADM = ("Marta Oliveira", "Administrador")


def pagina_ecra(menu, ativo, quem, corpo, i_menu=None, classe="", largura=1100):
    return (f'<div class="ecra {classe}" style="width:{largura}px">{topo(menu, ativo, *quem, i=i_menu)}'
            f'<div class="corpo">{corpo}</div></div>')


# ------------------------------------------------------------------------ os ecrãs

ECRAS = []


def ecra(ficheiro, titulo, ucs, requisitos, regras, resumo, notas):
    def registar(funcao):
        ECRAS.append(dict(ficheiro=ficheiro, titulo=titulo, ucs=ucs, requisitos=requisitos, regras=regras,
                          resumo=resumo, notas=notas, desenho=funcao))
        return funcao
    return registar


@ecra("01-entrar", "Entrar", "UC01", "RF01, RF04, RS01, RS03, RS06, RI07", "",
      "Único ecrã que se vê sem ter sessão iniciada.",
      [("Mensagem igual para um utilizador que não existe e para uma palavra-passe errada, para não revelar que contas existem (RS03, RI07).",),
       ("Dois campos e um botão. O campo da palavra-passe esconde o que se escreve e aceita o gestor de palavras-passe do navegador (RS02).",),
       ("Depois de 5 tentativas falhadas seguidas a conta fica bloqueada 15 minutos; o aviso diz quanto falta (RS03).",),
       ("Não há «criar conta» nem «recuperar palavra-passe»: as contas são criadas pelo Administrador (RF02).",)])
def _entrar():
    corpo = f"""
    <div class="corpo estreito" style="padding-top:36px">
      <h2 class="t">Entrar</h2><p class="sub">Use a conta que o Administrador lhe criou.</p>
      {bloco("aviso erro", "Utilizador ou palavra-passe incorretos.", 1)}
      <p class="ajuda" style="margin:-6px 0 8px">Depois da 5.ª tentativa falhada seguida, em vez da mensagem acima:</p>
      {bloco("aviso amb", "A conta fica bloqueada durante 15 minutos depois de 5 tentativas falhadas.", 3)}
      <div class="rel">{n(2, "esq")}{campo("Utilizador", "rmoreira")}{campo("Palavra-passe", "••••••••••")}</div>
      {botao("Entrar", "p")}
      <p class="ajuda rel" style="margin-top:18px">{n(4, "esq")}As contas são criadas pelo Administrador.</p>
    </div>"""
    return (f'<div class="ecra" style="width:760px"><div class="topo"><div class="logo"><b></b>GesRec</div></div>{corpo}'
            f'<div style="height:34px"></div></div>')


@ecra("02-painel-tecnico", "Início do Técnico de Processo", "UC05, UC06, UC07, UC10", "RF04, RF07, RF13, RF18, RI02, RI05", "RN09",
      "O que precisa da atenção do Técnico de Processo, num olhar.",
      [("O menu mostra só o que o perfil pode fazer (RI02). Cada perfil tem o seu, e o servidor volta a verificar a permissão (RS04).",),
       ("Quatro números: rascunhos, versões à espera de aprovação, versões aprovadas e máquinas ativas sem receita. O último fica destacado quando não é zero (RI05).",),
       ("Rascunhos por acabar, com ligação direta ao editor, e o botão para criar uma receita nova (RF07).",),
       ("Versões rejeitadas, com o comentário do Aprovador à vista, para o Técnico corrigir (RF13).",),
       ("Máquinas ativas sem receita vigente, com ligação para atribuir uma versão aprovada (RF18, RN09).",)])
def _painel_tecnico():
    numeros = (bloco("num", "<b>1</b><span>rascunhos</span>") + bloco("num", "<b>1</b><span>à espera de aprovação</span>")
               + bloco("num", "<b>3</b><span>versões aprovadas</span>") + bloco("num alerta", "<b>1</b><span>máquinas ativas sem receita</span>"))
    corpo = f"""
    <h2 class="t">Olá, Rui</h2><p class="sub">Técnico de Processo. Resumo do que precisa da sua atenção.</p>
    {bloco("numeros", numeros, 2).replace('class="numeros rel"', 'class="numeros rel" style="grid-template-columns:repeat(4,1fr);margin-bottom:16px"')}
    <div class="linha esp">
      {bloco("painel col", f'<div class="linha entre centro esp-s"><h3 class="s" style="margin:0">Rascunhos por acabar</h3>{botao("Nova receita", "peq")}</div><p><b class="mono">REC-003</b> versão 2<br><span class="suave peq">Cura de resina epóxi</span></p>', 3)}
      {bloco("painel col", '<h3 class="s">Rejeitadas</h3><p><b class="mono">REC-002</b> versão 2<br><span class="suave peq">Temperatura do cilindro acima do limite recomendado pelo fornecedor da matéria-prima.</span></p>', 4)}
    </div>
    {bloco("painel", f'<div class="linha entre centro esp-s"><h3 class="s" style="margin:0">Máquinas ativas sem receita vigente</h3><span class="peq" style="text-decoration:underline">Atribuir receitas</span></div><p style="margin:0"><b class="mono">INJ-05</b> <span class="suave">Injetora 5 (80 t)</span></p>', 5)}"""
    return pagina_ecra(TOPO_TEC, "Início", TEC, corpo, i_menu=1)


@ecra("03-receitas", "Lista de receitas", "UC05", "RF04, RF07, RF25, RI02, RI05, RI09", "",
      "Procurar uma receita e ver em que estado está a última versão.",
      [("Pesquisa por código, nome ou produto, e filtro pelas receitas que têm versões num dado estado (RF07, RI09).",),
       ("O estado aparece em texto e em cor, nunca só em cor (RI05).",),
       ("O botão «Nova receita» só aparece a quem pode criar receitas, o Técnico de Processo (RF04, RI02).",),
       ("A listagem é paginada; «Abrir» leva ao histórico de versões da receita (RF25).",)])
def _receitas():
    linhas = [
        ('<b class="mono">REC-001</b>', "Tampa PP 45 mm", "Tampa de polipropileno 45 mm", "3", "v3 " + selo("Em revisão", "amb").replace('<span class="selo amb">', '<span class="selo amb rel">' + n(2, "dir")), "1", botao("Abrir", "peq")),
        ('<b class="mono">REC-002</b>', "Caixa ABS 120x80", "Caixa técnica em ABS 120x80", "2", "v2 " + selo("Rejeitada", "vm"), "1", botao("Abrir", "peq")),
        ('<b class="mono">REC-003</b>', "Cura de resina epóxi", "Peça em resina epóxi", "2", "v2 " + selo("Rascunho"), "1", botao("Abrir", "peq")),
    ]
    corpo = f"""
    <div class="linha entre esp"><div><h2 class="t">Receitas</h2><p class="sub" style="margin:0">Receitas e versões de cada uma.</p></div>{bloco("", botao("Nova receita", "p"), 3)}</div>
    {bloco("filtros", campo("Pesquisa", "", "", ajuda="") .replace('class="entrada', 'style="width:300px" class="entrada').replace("&nbsp;", "código, nome ou produto") + campo("Com versão", "Qualquer estado", "sel") + botao("Filtrar", "p"), 1).replace('<i class="n ">1</i>', n(1, "esq"))}
    {tabela(["Código", "Receita", "Produto", "Versões", "Última versão", "Aprovadas", ""], linhas)}
    {paginacao("3 registos", 4, paginas=1).replace('<i class="n ">4</i>', n(4, "esq"))}"""
    return pagina_ecra(TOPO_TEC, "Receitas", TEC, corpo)


@ecra("04-versao", "Ficha de uma versão", "UC06, UC08, UC09, UC13, UC15", "RF08, RF11, RF13, RF14, RF15, RF17, RF28, RF29, RI05, RI06, RI08, RI13", "RN01, RN02, RN04, RN05",
      "Tudo sobre uma versão: quem a fez, em que estado está, os parâmetros e o que se pode fazer a seguir. Aqui, a versão 3 em revisão, vista pelo Aprovador.",
      [("Exportar a ficha da versão em PDF e a lista de parâmetros em CSV (RF28, RF29).",),
       ("Quadro de identificação, como na legenda de um desenho técnico: receita, produto, versão, autor e datas. O carimbo mostra o estado em texto e em cor (RI05).",),
       ("Tabela de parâmetros com mínimo, nominal e máximo. A faixa desenha a tolerância: a barra azul vai do mínimo ao máximo e o traço escuro marca o nominal.",),
       ("Painel de decisão, só para o Aprovador e só em versões em revisão. A rejeição exige comentário (RF13, RN05) e as duas decisões pedem confirmação (RI06). Quem criou a versão vê aqui um aviso em vez do formulário: quem cria não decide (RF14, RN04).",),
       ("Comparar com outra versão da mesma receita (RF17, RI08). Numa versão aprovada, o painel de decisão dá lugar a «Retirar de uso», que pede o motivo (RF15, RN05), e a «Em uso», com as máquinas e o envio simulado (RI13).",)])
def _versao():
    linhas = [
        ('<b>Pressão de compactação</b>', "bar", "440", "<b>470</b>", "500", faixa()),
        ('<b>Pressão de injeção</b>', "bar", "950", "<b>1000</b>", "1050", faixa()),
        ('<b>Temperatura do cilindro</b>', "°C", "220", "<b>225</b>", "230", faixa()),
        ('<b>Temperatura do molde</b>', "°C", "35", "<b>40</b>", "45", faixa()),
        ('<b>Tempo de arrefecimento</b>', "s", "19", "<b>21</b>", "23", faixa()),
        ('<b>Velocidade de injeção</b>', "mm/s", "55", "<b>60</b>", "65", faixa()),
    ]
    tab = tabela(["Parâmetro", "Unidade", "Mínimo", "Nominal", "Máximo", "Faixa"], linhas, titulo="Parâmetros (6)", i=3)
    tab = tab.replace('<td>bar</td><td>', '<td>bar</td><td class="num-c">').replace("<td>440</td>", '<td class="num-c">440</td>')
    legenda = f"""
    <div class="legenda rel">{n(2)}
      <div><small>Receita</small><span class="g">Tampa PP 45 mm</span></div>
      <div><small>Produto</small>Tampa de polipropileno 45 mm</div>
      <div><small>Versão</small><span class="g mono">3</span></div>
      <div class="carimbo"><div class="carimbo-caixa" style="border-color:#8a5a00;color:#8a5a00">Em revisão<br><small>submetida em 25/11/2026</small></div></div>
      <div><small>Criada por</small>Rui Moreira<br><span class="suave peq">24/11/2026 09:30</span></div>
      <div><small>Submetida em</small>25/11/2026 08:45</div>
      <div><small>Aprovada por</small>—</div>
    </div>"""
    direita = f"""
    {bloco("painel esp", f'<h3 class="s">Decisão</h3>{campo("Comentário", "", "area", ajuda="Obrigatório para rejeitar. Opcional para aprovar.")}<div class="linha" style="gap:10px">{botao("Aprovar", "p")}{botao("Rejeitar", "perigo")}</div>', 4)}
    {bloco("painel esp", f'<h3 class="s">Comparar</h3>{campo("Com a versão", "2 (aprovada)", "sel")}{botao("Ver diferenças")}', 5)}
"""
    corpo = f"""
    <p class="migalhas">Receitas / REC-001</p>
    <div class="linha entre esp"><h2 class="t"><span class="mono">REC-001</span> versão 3</h2>{bloco("linha", botao("Ficha em PDF") + botao("Exportar CSV"), 1)}</div>
    {legenda}
    <div class="linha"><div class="c2">{tab}</div><div class="col">{direita}</div></div>"""
    return pagina_ecra(TOPO_APR, "Receitas", APR, corpo)


@ecra("05-editor", "Editor de parâmetros", "UC06, UC07", "RF08, RF09, RF10, RF11, RF12, RI04, RI06, RI07", "RN02, RN06, RN07, RN08",
      "Onde o Técnico de Processo escreve os valores de uma versão em rascunho. Só os rascunhos se editam.",
      [("Cada linha é um parâmetro da versão. Os limites absolutos do parâmetro aparecem por baixo do nome (RN07).",),
       ("Verificação imediata de mínimo ≤ nominal ≤ máximo e dos limites absolutos, com o erro escrito junto à linha e os campos assinalados (RF09, RI04, RI07).",),
       ("Retirar uma linha. A alteração só se grava quando se carrega em «Guardar», tudo de uma vez (RNF06).",),
       ("Última linha para acrescentar um parâmetro do catálogo. Um parâmetro só pode estar uma vez na versão (RN08).",),
       ("Notas da versão: o que mudou e porquê, para ajudar quem vai aprovar (RF11).",),
       ("«Guardar rascunho» é o botão por omissão (a tecla Enter grava, nunca retira uma linha). «Guardar e submeter» envia para aprovação e pede confirmação (RF12, RI06); sem parâmetros não se submete (RN06).",)])
def _editor():
    def linha(nome, lim, un, mn, nom, mx, erro="", b_nom=None, b_ret=None):
        cl = "erro" if erro else "cheia"
        e = f'<p class="msg-erro">{erro}</p>' if erro else ""
        bn = n(b_nom) if b_nom else ""
        br = n(b_ret) if b_ret else ""
        rn = " rel" if b_nom else ""
        rr = " rel" if b_ret else ""
        return (f'<tr class="{"ret" if erro else ""}"><td><b>{nome}</b><br><span class="suave peq">{lim}</span>{e}</td><td>{un}</td>'
                f'<td><div class="entrada {cl} dir mono">{mn}</div></td>'
                f'<td><div class="entrada {cl} dir mono{rn}">{bn}{nom}</div></td>'
                f'<td><div class="entrada {cl} dir mono">{mx}</div></td>'
                f'<td><span class="btn perigo peq{rr}">{br}Retirar</span></td></tr>')
    nova = (f'<tr style="background:#e6ebf5"><td><span class="peq">Acrescentar parâmetro</span>'
            f'<div class="entrada sel rel" style="margin-top:4px">{n(4)}Escolher…</div></td><td></td>'
            '<td><div class="entrada">&nbsp;</div></td><td><div class="entrada">&nbsp;</div></td><td><div class="entrada">&nbsp;</div></td><td></td></tr>')
    tab = (f'<div class="caixa-tab rel">{n(1)}<h3>Parâmetros da versão</h3>'
           '<table class="tab"><thead><tr><th>Parâmetro</th><th>Unidade</th><th>Mínimo</th><th>Nominal</th><th>Máximo</th><th></th></tr></thead><tbody>'
           + linha("Temperatura da estufa", "Limites absolutos: 40 a 250 °C", "°C", "120", "999", "1200", "O máximo não pode ser superior a 250.", b_nom=2)
           + linha("Tempo de cura", "Limites absolutos: 5 a 480 min", "min", "75", "80", "85", b_ret=3)
           + nova + '</tbody></table></div>')
    corpo = f"""
    <p class="migalhas">Receitas / REC-003 / versão 2</p>
    <h2 class="t">Editar parâmetros</h2><p class="sub">Cura de resina epóxi, versão 2 {selo("Rascunho")}</p>
    {tab}
    <div style="height:14px"></div>
    {bloco("painel esp", campo("Notas da versão (opcional)", "Cura um pouco mais quente e mais curta.", "area", ajuda="O que mudou e porquê. Ajuda quem vai aprovar."), 5)}
    {bloco("painel linha centro", botao("Guardar rascunho", "p") + botao("Guardar e submeter") + botao("Voltar sem guardar") + '<span class="peq suave">Mínimo ≤ nominal ≤ máximo, dentro dos limites absolutos do parâmetro.</span>', 6)}"""
    return pagina_ecra(TOPO_TEC, "Receitas", TEC, corpo)


@ecra("06-comparar", "Comparação de duas versões", "UC13", "RF17, RI05, RI08", "RN03",
      "Ver, parâmetro a parâmetro, o que mudou entre duas versões da mesma receita.",
      [("Resumo em números: quantos parâmetros foram alterados, acrescentados, retirados e quantos ficaram iguais (RF17).",),
       ("As duas versões lado a lado, com os valores mínimo, nominal e máximo de cada uma (RI08).",),
       ("A linha fica realçada e tem uma etiqueta em texto («Alterado», «Retirado», «Acrescentado»), para não depender só da cor (RI05).",),
       ("Só se comparam versões da mesma receita; o número da versão é sequencial e nunca se repete (RN03).",)])
def _comparar():
    def lin(p, un, a, b, estado, cl):
        sel = {"Alterado": "amb", "Retirado": "vm", "Acrescentado": "ok", "Igual": "cinza"}[estado]
        return ([f"<b>{p}</b>", un] + [f'<span class="mono">{x}</span>' for x in a] + [f'<span class="mono">{x}</span>' for x in b] + [selo(estado, sel)], cl)
    dados = [lin("Pressão de compactação", "bar", ("440", "470", "500"), ("440", "470", "500"), "Igual", ""),
             lin("Pressão de injeção", "bar", ("930", "980", "1030"), ("950", "1000", "1050"), "Alterado", "alt"),
             lin("Temperatura do cilindro", "°C", ("220", "225", "230"), ("220", "225", "230"), "Igual", ""),
             lin("Temperatura do molde", "°C", ("35", "40", "45"), ("35", "40", "45"), "Igual", ""),
             lin("Tempo de arrefecimento", "s", ("18", "20", "22"), ("19", "21", "23"), "Alterado", "alt"),
             lin("Tempo de ciclo", "s", ("35", "38", "41"), ("—", "—", "—"), "Retirado", "ret"),
             lin("Velocidade de injeção", "mm/s", ("55", "60", "65"), ("55", "60", "65"), "Igual", "")]
    numeros = "".join(bloco("num", f"<b>{a}</b><span>{b}</span>") for a, b in (("2", "alterados"), ("0", "acrescentados"), ("1", "retirados"), ("4", "iguais")))
    corpo = f"""
    <p class="migalhas">Receitas / REC-001</p><h2 class="t">Comparar versões</h2><p class="sub">REC-001: versão 2 (aprovada) e versão 3 (em revisão).</p>
    <div class="numeros esp rel" style="grid-template-columns:repeat(4,1fr)">{n(1)}{numeros}</div>
    {tabela(["Parâmetro", "Un.", "V2 mín.", "V2 nom.", "V2 máx.", "V3 mín.", "V3 nom.", "V3 máx.", "Diferença"], [d[0] for d in dados], [d[1] for d in dados], i=2).replace('<i class="n">2</i>', n(2))}"""
    corpo = corpo.replace('<td><span class="selo amb">Alterado</span>', f'<td><span class="selo amb rel">{n(3, "dir")}Alterado</span>', 1)
    corpo += f'<p class="ajuda rel" style="margin-top:12px">{n(4, "esq")}Só se comparam versões da mesma receita.</p>'
    return pagina_ecra(TOPO_TEC, "Receitas", TEC, corpo)


@ecra("07-aprovacoes", "Fila de aprovações e confirmação", "UC08, UC09", "RF13, RF14, RF16, RI06", "RN04, RN05",
      "As versões que esperam decisão e a caixa que pede confirmação antes de rejeitar.",
      [("As versões em revisão aparecem da mais antiga para a mais recente, para ninguém esperar mais do que os outros (RF16). Cada linha diz quem criou a versão, quando foi submetida, quantos parâmetros tem e o que mudou.",),
       ("«Analisar» abre a ficha da versão, onde se decide. Quem criou a versão vê ali um aviso em vez do formulário, porque quem cria não decide (RF14, RN04).",),
       ("Na ficha da versão, «Aprovar» e «Rejeitar» pedem confirmação: a caixa diz exatamente o que vai acontecer e permite cancelar (RI06). Para rejeitar, o comentário é obrigatório (RN05).",)])
def _aprovacoes():
    linhas = [
        ('<b class="mono">REC-001</b> <span class="suave">Tampa PP 45 mm</span>', "v3", "Rui Moreira", "25/11/2026 08:45", "6",
         "Aumento da pressão de injeção para reduzir rechupes; o tempo de ciclo sai da receita.", botao("Analisar", "p peq")),
    ]
    tab = tabela(["Receita", "Versão", "Criada por", "Submetida em", "Parâmetros", "Notas", ""], linhas, i=1)
    tab = tab.replace('<span class="btn p peq">Analisar</span>', f'<span class="btn p peq rel">{n(2, "dir")}Analisar</span>')
    corpo = f"""<h2 class="t">Versões por aprovar</h2><p class="sub">Da mais antiga para a mais recente.</p>{tab}<div style="height:250px"></div>"""
    dialogo = f"""<div class="dialogo-fundo" style="align-items:end;padding-bottom:30px"><div class="dialogo rel">{n(3)}<h3>Confirmar</h3><p>Rejeitar a versão 3 de REC-001?</p>
      <div class="linha fim" style="gap:10px">{botao("Cancelar")}{botao("Confirmar", "p")}</div></div></div>"""
    return (f'<div class="ecra" style="width:1100px">{topo(TOPO_APR, "Aprovações", *APR)}<div class="corpo">{corpo}</div>{dialogo}</div>')


@ecra("08-atribuicoes", "Atribuições de receitas às máquinas", "UC10", "RF18, RF19, RI05, RI06", "RN09, RN10, RN11",
      "Escolher que versão aprovada cada máquina deve usar, e retirá-la quando deixar de servir.",
      [("Só se oferecem versões aprovadas e máquinas ativas; o servidor volta a verificar (RF18, RN09). Sem data de início, a receita passa a vigorar logo.",),
       ("Para a mesma máquina e a mesma receita só há uma atribuição em aberto (RN10). Uma máquina pode ter várias receitas, como a INJ-02.",),
       ("A situação em texto e em cor: «Vigente», «Agendada» (início no futuro) ou «Terminada» (RI05). «Em curso» avisa que há um lote a decorrer na máquina.",),
       ("«Terminar» pede confirmação (RI06) e define a data de fim (RF19). Não se termina com um lote em curso. Quando uma versão fica obsoleta, as suas atribuições terminam sozinhas (RN11).",)])
def _atribuicoes():
    form = bloco("painel esp", f"""<h3 class="s">Atribuir uma receita</h3>
      <div class="linha centro">{campo("Máquina", "INJ-05 Injetora 5 (80 t)", "sel")}{campo("Versão aprovada", "REC-001 v2", "sel")}{campo("Início (opcional)", "agora", "sel")}<div style="margin-top:6px">{botao("Atribuir", "p")}</div></div>""", 1)
    filtros = bloco("filtros", campo("Máquina", "Todas", "sel") + campo("Mostrar", "Só as em aberto", "sel") + botao("Filtrar"))
    linhas = [
        ("<b class='mono'>EST-01</b>", "REC-003 Cura de resina epóxi", "v1", "12/10/2026 08:00", "—", selo("Vigente", "ok"), "Rui Moreira", botao("Terminar", "perigo peq")),
        ("<b class='mono'>INJ-01</b>", "REC-001 Tampa PP 45 mm", "v2", "06/10/2026 07:30", "—", selo("Vigente", "ok") + " " + selo("Em curso", "amb"), "Rui Moreira", botao("Terminar", "perigo peq")),
        ("<b class='mono'>INJ-02</b>", "REC-002 Caixa ABS 120x80", "v1", "20/10/2026 08:00", "—", selo("Vigente", "ok"), "Sofia Almeida", botao("Terminar", "perigo peq")),
        ("<b class='mono'>INJ-02</b>", "REC-001 Tampa PP 45 mm", "v2", "06/10/2026 09:05", "—", selo("Vigente", "ok"), "Rui Moreira", botao("Terminar", "perigo peq")),
    ]
    tab = tabela(["Máquina", "Receita", "Versão", "Início", "Fim", "Situação", "Atribuída por", ""], linhas, i=None)
    tab = tab.replace("<td>REC-002 Caixa ABS 120x80</td>", f"<td class=\"rel\">{n(2, 'dir')}REC-002 Caixa ABS 120x80</td>", 1)
    tab = tab.replace('<span class="selo ok">Vigente</span>', f'<span class="selo ok rel">{n(3, "esq")}Vigente</span>', 1)
    tab = tab.replace('<span class="btn perigo peq">Terminar</span>', f'<span class="btn perigo peq rel">{n(4, "esq")}Terminar</span>', 1)
    corpo = f"""<h2 class="t">Atribuições às máquinas</h2><p class="sub">Que versão aprovada vigora em cada máquina.</p>{form}{filtros}{tab}"""
    return pagina_ecra(TOPO_TEC, "Atribuições", TEC, corpo)


@ecra("09-operador-maquinas", "Operador: escolher a máquina (tablet)", "UC11", "RF20, RI01, RI03, RI05", "RN09",
      "Primeiro ecrã do Operador depois de iniciar sessão, pensado para tablet e para dedos: o menu é só o que ele precisa.",
      [("Cartões e botões grandes, com pelo menos 44 px de altura, para usar com luvas ou com o dedo (RI01, RI03).",),
       ("O estado da máquina e do lote em curso em texto e em cor (RI05).",),
       ("Uma máquina em manutenção ou sem receita vigente não deixa iniciar nada: o cartão diz porquê (RN09).",)])
def _operador_maquinas():
    def cartao(cod, nome, estado, cor, texto, i=None, ativo=True):
        return bloco("cartao-maq", f'<div class="linha entre centro"><b>{cod}</b>{selo(estado, cor)}</div><p style="margin:6px 0 10px">{nome}</p><p class="suave" style="margin:0 0 14px">{texto}</p>{botao("Abrir" if ativo else "Sem ação", "grande p" if ativo else "grande")}', i)
    corpo = f"""
    <h2 class="t">Receita da máquina</h2><p class="sub">Escolha a máquina onde vai trabalhar.</p>
    <div class="cartoes">
      {cartao("INJ-01", "Injetora 1 (150 t)", "Lote em curso", "amb", "Lote L2612-001, REC-001 versão 2", 1)}
      {cartao("INJ-02", "Injetora 2 (200 t)", "Ativa", "ok", "REC-001 e REC-002 vigentes", 2)}
      {cartao("EST-01", "Estufa de cura 1", "Ativa", "ok", "REC-003 versão 1 vigente")}
      {cartao("EXT-01", "Extrusora 1", "Em manutenção", "cast", "Sem receita vigente", 3, False)}
    </div>"""
    return pagina_ecra(TOPO_OP, "Receita da máquina", OPE, corpo, largura=900, classe="tablet")


@ecra("10-operador-receita", "Operador: receita vigente e lote (tablet)", "UC11, UC12", "RF20, RF21, RF22, RI03, RI06, RI11", "RN12, RN13, RN14",
      "A receita a usar, com os valores bem grandes, e a abertura e o fecho do lote.",
      [("O valor a usar de cada parâmetro é o que mais se destaca (RI03).",),
       ("Dos lados, o mínimo e o máximo. A faixa desenha o intervalo do mínimo ao máximo e marca o valor nominal (RI03).",),
       ("Campo do código do lote, que aceita um leitor de códigos de barras (funciona como um teclado). Já traz o código seguinte da sequência (RI11, RN14).",),
       ("«Iniciar lote» só funciona com receita vigente, máquina ativa e nenhum outro lote em curso nessa máquina (RF21, RN12). Enquanto há um lote em curso, o campo e o botão não aparecem.",),
       ("Lote em curso, desenhado por baixo só para mostrar os dois momentos do ecrã (no protótipo aparece por cima da receita): quantidade produzida, observações, e os botões «Concluir» e «Interromper», que pedem confirmação (RF22, RI06). Um lote terminado já não se altera (RN13).",)])
def _operador_receita():
    def par(nome, un, mn, nom, mx, i=None, i_faixa=None):
        return (f'<div class="op-linha"><div><span class="nome">{nome}</span><br><span class="suave peq">{un}</span></div>'
                f'<div><small>Mínimo</small><div class="lim">{mn}</div></div>'
                f'<div class="rel">{n(i) if i else ""}<small>Valor a usar</small><div class="nom">{nom}</div></div>'
                f'<div><small>Máximo</small><div class="lim">{mx}</div></div></div><div class="{"rel" if i_faixa else ""}" style="margin:2px 0 6px">{n(i_faixa) if i_faixa else ""}{faixa(True)}</div>')
    corpo = f"""
    <p class="migalhas">Máquinas</p>
    <h2 class="t"><span class="mono">INJ-02</span> Injetora 2 (200 t)</h2><p class="sub">Injeção de plástico, Pavilhão A, linha 2 {selo("Ativa", "ok")}</p>
    {bloco("painel esp", f'<h3 class="s"><span class="mono">REC-001</span> versão 2</h3>' + par("Pressão de compactação", "bar", "440", "470", "500", 1, 2) + par("Pressão de injeção", "bar", "930", "980", "1030")
           + f'<div class="linha centro" style="margin-top:12px"><div class="col rel">{n(3, "esq")}{campo("Código do lote", "L2612-002", "mono", ajuda="Leia o código de barras ou escreva-o.")}</div><div class="rel" style="margin-top:-8px">{n(4)}{botao("Iniciar lote", "grande p")}</div></div>')}
    {bloco("painel", f'<h3 class="s">Lote em curso <span class="mono">L2612-001</span> (INJ-02)</h3><div class="linha centro">{campo("Quantidade produzida", "", "mono")}<div class="col">{campo("Observações", "")}</div></div><div class="linha" style="gap:10px">{botao("Concluir lote", "grande p")}{botao("Interromper lote", "grande perigo")}</div>', 5)}"""
    return pagina_ecra(TOPO_OP, "Receita da máquina", OPE, corpo, largura=900, classe="tablet")


@ecra("11-lote", "Rastreabilidade de um lote", "UC14, UC15", "RF23, RF27, RF29, RI05", "RN03, RN13",
      "A prova do que foi usado num lote: que máquina, que versão, que valores e quem aprovou.",
      [("Quadro de identificação do lote: receita, máquina, versão, operador, início, fim e quantidade. O carimbo diz quem aprovou a versão e quando (RF27).",),
       ("Os valores da versão que estava em uso. Como uma versão aprovada nunca se altera, esta tabela é sempre a verdade desse lote (RN03, RN13).",),
       ("Relatório do lote em PDF, para juntar a uma reclamação ou a uma auditoria (RF29).",)])
def _lote():
    legenda = f"""
    <div class="legenda rel">{n(1)}
      <div><small>Receita</small><span class="g">Tampa PP 45 mm</span></div>
      <div><small>Máquina</small><span class="mono">INJ-01</span></div>
      <div><small>Versão</small><span class="g mono">2</span></div>
      <div class="carimbo"><div class="carimbo-caixa">Versão aprovada<br><small>Carlos Pinto, 05/10/2026</small></div></div>
      <div><small>Operador</small>Tiago Costa</div><div><small>Início</small>07/10/2026 08:00</div>
      <div><small>Fim</small>07/10/2026 15:50<br><span class="suave peq">4500 peças</span></div>
    </div>"""
    linhas = [('<b>Pressão de compactação</b>', "bar", "440", "<b>470</b>", "500", faixa()),
              ('<b>Pressão de injeção</b>', "bar", "930", "<b>980</b>", "1030", faixa()),
              ('<b>Temperatura do cilindro</b>', "°C", "220", "<b>225</b>", "230", faixa()),
              ('<b>Temperatura do molde</b>', "°C", "35", "<b>40</b>", "45", faixa()),
              ('<b>Tempo de arrefecimento</b>', "s", "18", "<b>20</b>", "22", faixa()),
              ('<b>Tempo de ciclo</b>', "s", "35", "<b>38</b>", "41", faixa()),
              ('<b>Velocidade de injeção</b>', "mm/s", "55", "<b>60</b>", "65", faixa())]
    tab = tabela(["Parâmetro", "Unidade", "Mínimo", "Nominal", "Máximo", "Faixa"], linhas, titulo="Valores da receita usados neste lote", i=2)
    corpo = f"""<p class="migalhas">Lotes</p>
    <div class="linha entre esp"><h2 class="t">Lote <span class="mono">L2610-001</span> {selo("Concluída", "ok")}</h2>{bloco("", botao("Relatório em PDF"), 3)}</div>
    {legenda}{tab}
    <p class="ajuda">Os valores vêm da versão aprovada, que não se pode alterar. Por isso este registo mostra sempre o que estava em vigor quando o lote foi feito.</p>"""
    return pagina_ecra(TOPO_APR, "Lotes", APR, corpo)


@ecra("12-auditoria", "Auditoria", "UC14, UC15", "RF24, RF26, RF28, RS10, RS11, RI09", "RN15",
      "Quem fez o quê e quando. Só se lê; nada se altera nem se apaga.",
      [("Filtros por utilizador, tipo de objeto, ação e período (RF24, RI09).",),
       ("Só há consulta: não há botões de alterar nem de apagar, e a base de dados também o impede (RN15, RS10).",),
       ("Exportar o resultado do filtro em CSV, com ponto e vírgula e acentos certos para abrir no Excel (RF28).",),
       ("Também ficam registados os inícios de sessão, as tentativas falhadas e as mudanças de perfil (RS11).",)])
def _auditoria():
    linhas = [("11/12/2026 14:00", "Tiago Costa", "Iniciar lote", "Execução #7", "L2612-001 em INJ-01"),
              ("25/11/2026 08:45", "Rui Moreira", "Submeter", "Versão #3", "REC-001 v3"),
              ("12/11/2026 10:20", "Carlos Pinto", "Rejeitar", "Versão #5", "REC-002 v2: temperatura acima do limite recomendado"),
              ("02/11/2026 08:01", "Desconhecido", "Login falhado", "Utilizador", "Utilizador desconhecido: jsilva")]
    filtros = bloco("filtros", campo("Utilizador", "", "") + campo("Sobre", "Tudo", "sel") + campo("Ação", "Todas", "sel") + campo("De", "") + campo("Até", "") + botao("Filtrar", "p"), 1).replace('<i class="n ">1</i>', n(1, "esq"))
    tab = tabela(["Quando", "Utilizador", "Ação", "Sobre", "Detalhe"], linhas, i=2)
    corpo = f"""<div class="linha entre esp"><div><h2 class="t">Auditoria</h2><p class="sub" style="margin:0">Quem fez o quê e quando. Os registos só se acrescentam: não se alteram nem se apagam.</p></div>{bloco("", botao("Exportar CSV"), 3)}</div>
    {filtros}{tab.replace("<td>Login falhado</td>", f'<td class="rel">{n(4, "esq")}Login falhado</td>')}{paginacao("30 registos")}"""
    return pagina_ecra(TOPO_ADM, "Auditoria", ADM, corpo)


@ecra("13-utilizadores", "Utilizadores", "UC02", "RF02, RF04, RS03, RS04", "RN16",
      "Gestão das contas pelo Administrador: a lista e, noutra página, o formulário. O mesmo desenho serve as máquinas (UC03) e os parâmetros (UC04).",
      [("Só o Administrador vê este ecrã; o servidor recusa o acesso aos outros perfis (RF04, RS04).",),
       ("Pesquisa por nome, utilizador ou e-mail e filtro por perfil (RF02).",),
       ("A coluna «Conta» diz se a conta está ativa, desativada ou bloqueada por tentativas falhadas (RS03). As contas desativadas ficam esbatidas na lista.",),
       ("«Editar» abre o formulário. Não há botão de apagar: as contas desativam-se, para manter a rastreabilidade (RN16).",)])
def _utilizadores():
    nomes = [("Carlos Pinto", "cpinto", "carlos.pinto@fabrica.example", "Aprovador (Qualidade)"),
             ("Inês Rocha", "irocha", "ines.rocha@fabrica.example", "Operador"),
             ("Marta Oliveira", "admin", "marta.oliveira@fabrica.example", "Administrador"),
             ("Rui Moreira", "rmoreira", "rui.moreira@fabrica.example", "Técnico de Processo"),
             ("Sofia Almeida", "salmeida", "sofia.almeida@fabrica.example", "Técnico de Processo"),
             ("Tiago Costa", "tcosta", "tiago.costa@fabrica.example", "Operador")]
    linhas = [(a, f'<span class="mono">{b}</span>', c, d, selo("Ativa", "ok"), botao("Editar", "peq")) for a, b, c, d in nomes]
    filtros = bloco("filtros", campo("Pesquisar", "", "").replace('class="entrada', 'style="width:420px" class="entrada').replace("&nbsp;", "nome, utilizador ou e-mail")
                    + campo("Perfil", "Todos", "sel") + botao("Filtrar"), 2)
    tab = tabela(["Nome", "Utilizador", "E-mail", "Perfil", "Conta", ""], linhas, i=1)
    tab = tab.replace('<span class="selo ok">Ativa</span>', f'<span class="selo ok rel">{n(3, "esq")}Ativa</span>', 1)
    tab = tab.replace('<span class="btn peq">Editar</span>', f'<span class="btn peq rel">{n(4, "esq")}Editar</span>', 1)
    corpo = f"""<div class="linha entre esp"><h2 class="t">Utilizadores</h2>{botao("Novo utilizador", "p")}</div>
    {filtros}{tab}{paginacao("6 registos", paginas=1)}"""
    return pagina_ecra(TOPO_ADM, "Utilizadores", ADM, corpo)


@ecra("14-utilizador-formulario", "Utilizador: criar e editar", "UC02", "RF02, RF03, RS02, RS03, RS12", "RN16",
      "O formulário do Administrador para criar uma conta ou editar uma que existe.",
      [("Só se guardam o nome, o nome de utilizador e o e-mail de cada pessoa (RS12). O nome de utilizador não se altera depois de criado.",),
       ("A palavra-passe inicial tem de ter pelo menos 10 caracteres, com letras e números; na base de dados fica só o resumo criptográfico (RS02, RS03). Ao editar, o campo é opcional e serve para repor a palavra-passe e desbloquear a conta.",),
       ("Ao editar aparece o campo «Conta», para desativar. As contas não se apagam, para manter o histórico (RN16). O Administrador não se desativa nem muda o seu próprio perfil, para o sistema nunca ficar sem quem o administre.",)])
def _utilizador_formulario():
    form = bloco("painel", f"""<div class="linha"><div class="col rel">{n(1, "esq")}{campo("Nome completo", "")}</div><div class="col">{campo("Nome de utilizador", "", ajuda="Letras minúsculas, números, ponto, hífen ou sublinhado.")}</div></div>
      <div class="linha"><div class="col">{campo("E-mail", "")}</div><div class="col">{campo("Perfil", "Escolher…", "sel")}</div></div>
      <div class="rel">{n(2, "esq")}{campo("Palavra-passe inicial", "", "", ajuda="Pelo menos 10 caracteres, com letras e números.")}</div>
      <div class="rel">{n(3, "esq")}{campo("Conta (só ao editar)", "Ativa", "sel", ajuda="As contas não se apagam: desativam-se, para manter o histórico.")}</div>
      <div class="linha" style="margin-top:6px">{botao("Guardar", "p")}{botao("Cancelar")}</div>""")
    corpo = f"""<p class="migalhas">Utilizadores</p><h2 class="t">Novo utilizador</h2>{form}"""
    return pagina_ecra(TOPO_ADM, "Utilizadores", ADM, corpo)


# ---------------------------------------------------------------- páginas e galeria

def pagina_html(i, e, anterior, seguinte):
    notas = "".join(f'<li>{n_fora(k + 1)}<span>{t[0]}</span></li>' for k, t in enumerate(e["notas"]))
    nav_a = f'<a href="{anterior["ficheiro"]}.html">« {anterior["titulo"]}</a>' if anterior else "<span></span>"
    nav_s = f'<a href="{seguinte["ficheiro"]}.html">{seguinte["titulo"]} »</a>' if seguinte else ""
    regras = f' · <b>Regras de negócio:</b> {e["regras"]}' if e["regras"] else ""
    return f"""<!doctype html>
<html lang="pt-PT"><head><meta charset="utf-8"><title>{e["titulo"]} · mockup · GesRec</title>
<link rel="stylesheet" href="../wireframe.css"></head>
<body><div class="folha">
<div class="navega"><a href="../index.html">Todos os ecrãs</a>{nav_a.replace("<span></span>", "")}<span class="sep">{nav_s}</span></div>
<h1>{i:02d}. {e["titulo"]}</h1>
<p class="meta"><b>Casos de uso:</b> {e["ucs"]} · <b>Requisitos:</b> {e["requisitos"]}{regras}</p>
<p class="meta">{e["resumo"]}</p>
<div class="moldura" id="moldura">{e["desenho"]()}</div>
<ol class="legenda-notas">{notas}</ol>
</div></body></html>"""


def galeria_html():
    cartoes = ""
    for i, e in enumerate(ECRAS, 1):
        cartoes += (f'<a class="cartao" href="ecras/{e["ficheiro"]}.html"><img src="png/{e["ficheiro"]}.png" alt="Mockup: {e["titulo"]}">'
                    f'<h2>{i:02d}. {e["titulo"]}</h2><p>{e["ucs"]} · {e["requisitos"]}</p></a>')
    return f"""<!doctype html>
<html lang="pt-PT"><head><meta charset="utf-8"><title>Mockups · GesRec</title><link rel="stylesheet" href="wireframe.css"></head>
<body><div class="folha"><h1>GesRec: mockups dos ecrãs</h1>
<p class="meta">Wireframes de baixa fidelidade, com os dados de exemplo da base de dados. Os círculos laranja numeram os elementos explicados em cada página,
com os casos de uso (UC), os requisitos (RF, RI, RS) e as regras de negócio (RN) a que respondem. A aplicação em <code>gesrec/</code> é o protótipo
funcional destes ecrãs; as capturas do protótipo estão em <code>docs/capturas/</code>.</p>
<div class="galeria">{cartoes}</div></div></body></html>"""


def escrever_html():
    (PASTA / "ecras").mkdir(exist_ok=True)
    for i, e in enumerate(ECRAS, 1):
        anterior = ECRAS[i - 2] if i > 1 else None
        seguinte = ECRAS[i] if i < len(ECRAS) else None
        (PASTA / "ecras" / f'{e["ficheiro"]}.html').write_text(pagina_html(i, e, anterior, seguinte), encoding="utf-8")
    (PASTA / "index.html").write_text(galeria_html(), encoding="utf-8")


def exportar_png():
    from playwright.sync_api import sync_playwright
    (PASTA / "png").mkdir(exist_ok=True)
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = nav.new_context(viewport={"width": 1400, "height": 1000}, device_scale_factor=2).new_page()
        for e in ECRAS:
            pg.goto((PASTA / "ecras" / f'{e["ficheiro"]}.html').as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(150)
            pg.locator("#moldura").screenshot(path=str(PASTA / "png" / f'{e["ficheiro"]}.png'))
            print("png", e["ficheiro"])
        nav.close()


if __name__ == "__main__":
    escrever_html()
    if "--sem-png" not in sys.argv:
        exportar_png()
        # a galeria usa os PNG; gera-se outra vez já com eles presentes
        escrever_html()
    print(len(ECRAS), "ecrãs")
