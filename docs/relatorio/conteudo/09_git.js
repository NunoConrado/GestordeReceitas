// Capítulo 9: controlo de versões (Git e GitHub). As tabelas e o gráfico vêm do próprio repositório (git.json).
const fs = require("fs");
const path = require("path");

const RAIZ = path.resolve(__dirname, "..", "..", "..");

// Para que serve cada ramo. O gerador confirma que a lista coincide com os ramos que existem no repositório.
const RAMOS = [
  ["main", "O ramo principal. Só recebe, por junção, trabalho que já foi testado; é o que se entrega."],
  ["feature/base-de-dados", "O script da base de dados (9 tabelas, 2 ligações N:N, gatilhos, vistas e dados de exemplo) e os respetivos testes."],
  ["correcao/um-lote-por-maquina", "Correção da regra RN12, que passou a impedir dois lotes em curso na mesma máquina."],
  ["feature/aplicacao", "O protótipo funcional (Flask), os testes da aplicação, as capturas de ecrã e os mockups."],
  ["docs/diagramas", "Os diagramas do relatório (casos de uso, processos, classes, modelo de dados e estados), gerados por código."],
  ["docs/relatorio", "O relatório, o gerador do relatório e a medição de desempenho."],
  ["correcao/tamanho-da-letra", "Correção do tamanho mínimo da letra (RI10) e o teste que o verifica."],
  ["correcao/nota-de-demonstracao", "O ecrã de entrada só mostra as contas de demonstração com `GESREC_DEMO=1` (RS16), e o teste que o verifica."],
];

const mensagemCurta = (s, n = 100) => (s.length > n ? s.slice(0, n - 1) + "…" : s);

module.exports = (c, d, L) => {
  const g = d.git;
  const existentes = new Set(g.ramos);
  for (const [r] of RAMOS) if (!existentes.has(r)) throw new Error("Ramo descrito mas inexistente no repositório: " + r + ". Corra extrair_dados.py --git.");
  for (const r of existentes) if (!RAMOS.some(([n]) => n === r)) throw new Error("Ramo sem descrição no capítulo do Git: " + r);

  const ordem = [...g.commits].reverse(); // do mais antigo para o mais recente
  const nFusoes = g.commits.filter((x) => x.pais.length > 1).length;
  const inicio = ordem.find((x) => x.assunto !== "Initial commit") || ordem[0];
  const paraOrdenar = (d) => d.split("/").reverse().join("-");
  const dias = [...new Set(g.commits.filter((x) => x.assunto !== "Initial commit").map((x) => x.data.slice(0, 10)))].sort((a, b) => paraOrdenar(a).localeCompare(paraOrdenar(b)));
  const arredondar = (n) => Math.floor(n / 10) * 10;
  const etiquetaDoCommit = {};
  for (const e of g.etiquetas) (etiquetaDoCommit[e.commit] = etiquetaDoCommit[e.commit] || []).push(e.nome);

  return [
    c.h1("Controlo de versões", { id: "git" }),
    c.p(`Todo o trabalho (código, base de dados, testes, diagramas, mockups e este relatório) está num repositório Git, publicado no GitHub em \`NunoConrado/gestordereceitas\`. O repositório tem mais de ${arredondar(g.ficheiros_seguidos)} ficheiros, ${g.commits.length} commits, ${g.ramos.length} ramos e ${g.etiquetas.length} ${g.etiquetas.length === 1 ? "etiqueta" : "etiquetas"}, e ${nFusoes} commits de junção: o que entra no ramo principal vem sempre de um ramo próprio. O histórico abaixo é o que o próprio Git regista.`),

    // ---------------------------------------------------------------------- o que está no repositório
    c.h2("O que está no repositório", { id: "git-org" }),
    ...c.tabela({
      id: "tab-repo", legenda: "Pastas e ficheiros do repositório.",
      cab: ["Caminho", "Conteúdo"], larg: [2700, 6700], fonte: 18, primeiraColunaNegrito: false,
      linhas: [
        ["`README.md`", "Como instalar, correr, testar e regenerar os documentos; as contas de demonstração."],
        ["`db/`", "O script `gesrec_schema.sql` (base de dados, gatilhos, vistas, dados de exemplo, consultas e testes) e o carregador `carregar_bd.py`."],
        ["`gesrec/`", "A aplicação: vistas, serviços, acesso aos dados, segurança, modelos HTML, estilos e tipos de letra."],
        ["`tests/`", "Os testes automáticos (base de dados, aplicação, segurança, funções de apoio e navegador)."],
        ["`scripts/`", "A medição de desempenho e as capturas de ecrã."],
        ["`docs/diagramas/`, `docs/mockups/`", "Os diagramas e os wireframes, com os programas que os geram."],
        ["`docs/capturas/`, `docs/desempenho/`", "As capturas do protótipo e os resultados da medição de desempenho."],
        ["`docs/relatorio/`", "O gerador do relatório, os dados que ele lê e o relatório em Word e em PDF."],
        ["`docs/versao-anterior/`", "O relatório da primeira versão deste trabalho, guardado para comparação."],
        ["`.github/workflows/`", "A definição da execução automática dos testes no GitHub."],
        ["`requirements.txt`, `requirements-dev.txt`, `.env.example`", "Dependências, dependências de desenvolvimento e exemplo de configuração."],
        ["`.gitignore`, `.gitattributes`", "O que o Git ignora (ambientes virtuais, ficheiros temporários e o `.env`) e a normalização das mudanças de linha."],
      ],
    }),
    c.p("Não vão para o repositório o ficheiro `.env`, com a configuração de cada máquina, nem os ambientes virtuais e os ficheiros temporários. As palavras-passe que aparecem nos documentos são só as das contas de demonstração, que existem para experimentar o protótipo e se trocam numa instalação real. A lista de turma que acompanha o enunciado não se guardou no repositório, por conter dados pessoais de outras pessoas."),

    // ---------------------------------------------------------------------- ramos
    c.h2("Ramos e fluxo de trabalho", { id: "git-ramos" }),
    c.p("O trabalho segue um fluxo simples. Cada tema desenvolve-se num ramo próprio, criado a partir do `main`, com um nome que diz o tipo de trabalho: `feature/` para funcionalidades, `correcao/` para correções e `docs/` para documentação. Quando o ramo está pronto e os testes passam, junta-se ao `main` com `git merge --no-ff`, que cria sempre um commit de junção e deixa o ramo visível no histórico. Os commits têm uma mensagem em português, no presente, a dizer o que muda («Acrescenta…», «Corrige…»), e cada um trata de uma coisa só.", { manter: true }),
    ...c.tabela({
      id: "tab-ramos", legenda: "Ramos do repositório.",
      cab: ["Ramo", "Para que serve"], larg: [3100, 6300], fonte: 18,
      linhas: RAMOS.map(([r, t]) => [`\`${r}\``, t]),
    }),

    // ---------------------------------------------------------------------- histórico
    c.h2("Histórico", { id: "git-hist" }),
    c.p(`O gráfico é o do comando \`git log --all --graph --oneline\`. Cada asterisco é um commit; as linhas que se separam e voltam a juntar são os ramos e as junções. O primeiro commit (\`${ordem[0].assunto}\`, ${ordem[0].data.slice(0, 10)}) foi criado com o repositório, no GitHub. O trabalho descrito neste relatório vai de ${inicio.data} a ${g.commits[0].data}.`, { manter: true }),
    ...c.codigo(g.grafico.map((l) => mensagemCurta(l, 104)).join("\n"), { tam: 14, manter: 2 }),
    c.p("A tabela seguinte lista os mesmos commits, do mais antigo para o mais recente. As junções («Junta…») são os commits de fusão dos ramos no `main`.", { manter: true, antes: 100 }),
    ...c.tabela({
      id: "tab-commits", legenda: "Commits do repositório, por ordem cronológica.",
      cab: ["Data", "Commit", "Mensagem"], larg: [1500, 1000, 6900], fonte: 16, alinhar: [null, "centro"],
      linhas: ordem.map((x) => [x.data, `\`${x.hash}\``, x.assunto + (etiquetaDoCommit[x.hash] ? ` (${etiquetaDoCommit[x.hash].join(", ")})` : "")]),
    }),
    c.p(`Os commits do trabalho concentram-se em ${dias.length === 1 ? "um dia" : dias.length + " dias"} (${dias.join(" e ")}), os dias em que o projeto foi refeito; o primeiro commit é o do repositório criado no GitHub. Seguem a ordem em que as partes ficaram prontas: primeiro a base de dados, depois a aplicação e os testes, depois os diagramas e o relatório. As datas são as reais, sem alterações. Esta lista acaba no último commit feito antes de se gerar o relatório: o commit que guarda o relatório já gerado, a sua junção ao \`main\` e a etiqueta da entrega vêm depois e não aparecem aqui. Do relatório da primeira versão, de novembro, guarda-se só o documento, em \`docs/versao-anterior/\`.`),

    // ---------------------------------------------------------------------- etiquetas
    ...(g.etiquetas.length ? [
      c.h2("Etiquetas", { id: "git-tags" }),
      c.p("As etiquetas marcam as versões que merecem ser reencontradas. São anotadas, isto é, guardam uma mensagem e fazem parte do histórico. A etiqueta `v1.0.0`, da entrega do trabalho, é criada sobre o commit que junta ao `main` o relatório já gerado, por isso só existe depois deste documento e não aparece na tabela.", { manter: true }),
      ...c.tabela({
        id: "tab-tags", legenda: "Etiquetas do repositório.",
        cab: ["Etiqueta", "Commit", "Mensagem"], larg: [1400, 1100, 6900], fonte: 18, alinhar: [null, "centro"],
        linhas: g.etiquetas.map((e) => [`\`${e.nome}\``, `\`${e.commit}\``, e.mensagem]),
      }),
    ] : []),

    // ---------------------------------------------------------------------- automação e comandos
    c.h2("Execução automática dos testes", { id: "git-ci" }),
    c.p("O ficheiro `.github/workflows/testes.yml` diz ao GitHub Actions para correr os testes a cada envio e a cada pedido de junção: arranca um MySQL, instala as dependências a partir de `requirements-dev.txt` e corre `python -m pytest tests`. **Esta execução no GitHub não foi verificada**, porque durante o desenvolvimento não houve acesso ao painel do GitHub Actions. Os mesmos comandos correram, com sucesso, numa instalação limpa (secção {sec:test-resultados})."),
    c.h2("Comandos mais usados", { id: "git-comandos" }),
    ...c.tabela({
      id: "tab-comandos", legenda: "Comandos de Git do dia a dia.",
      cab: ["Para quê", "Comando"], larg: [4200, 5200], fonte: 18,
      linhas: [
        ["Criar um ramo para um tema novo", "`git switch -c feature/nome`"],
        ["Ver o que mudou e juntar ao próximo commit", "`git status`, `git add caminho`"],
        ["Guardar a alteração com uma mensagem", "`git commit -m \"Acrescenta …\"`"],
        ["Juntar um ramo ao principal, deixando-o visível", "`git switch main`, `git merge --no-ff feature/nome`"],
        ["Marcar uma versão", "`git tag -a v1.0.0 -m \"Entrega do trabalho E2\"`"],
        ["Enviar para o GitHub, com as etiquetas", "`git push origin main`, `git push origin --tags`"],
        ["Ver o histórico em gráfico", "`git log --all --graph --oneline`"],
      ],
    }),
  ];
};
