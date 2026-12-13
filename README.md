# GesRec · Gestão de receitas de máquina

Trabalho E2 · Projeto n.º 7 · Área A. Produção e manutenção industrial.
Autor: Nuno Manuel Conrado Silva.

A GesRec é uma aplicação web para gerir as receitas das máquinas de uma fábrica. Guarda os parâmetros de cada
receita, controla as versões e a sua aprovação, atribui às máquinas as versões aprovadas e regista, em cada lote
produzido, a versão que foi usada. Assim, o Operador vê na máquina a receita certa e, mais tarde, é possível provar com
que valores se fabricou um lote.

O relatório do trabalho (requisitos, casos de uso, classes, base de dados, protótipo, testes e controlo de versões)
está em `docs/relatorio/saida/GesRec_relatorio_E2.docx` e em `.pdf`.

## O que há no repositório

| Pasta ou ficheiro | Conteúdo |
|---|---|
| `db/gesrec_schema.sql` | O script da base de dados para o MySQL Workbench: 9 tabelas (2 ligações N:N), 12 gatilhos, 3 vistas, dados de exemplo, a conta da aplicação, 8 consultas e 8 testes às regras. |
| `db/carregar_bd.py` | Carrega o script no MySQL a partir da linha de comandos. |
| `gesrec/` | A aplicação (Flask): vistas, serviços, acesso aos dados, segurança, modelos HTML, estilos e tipos de letra. |
| `tests/` | Os testes automáticos: base de dados, fluxos da aplicação, segurança, funções de apoio e navegador. |
| `Dockerfile`, `docker-compose.yml`, `iniciar_windows.bat` | Arranque local da aplicação e do MySQL com Docker Desktop no Windows. |
| `scripts/` | A medição de desempenho e as capturas de ecrã. |
| `docs/mockups/` | Os wireframes de cada ecrã (HTML e PNG) e o programa que os gera. |
| `docs/diagramas/` | Os diagramas (casos de uso, processos, classes, entidade-relação e estados) e o programa que os gera. |
| `docs/capturas/`, `docs/desempenho/` | As capturas do protótipo e os resultados da medição de desempenho. |
| `docs/relatorio/` | O gerador do relatório, os dados que ele lê e o relatório em Word e em PDF. |
| `docs/versao-anterior/` | O relatório da primeira versão do trabalho (novembro de 2026), guardado para comparação. |

## Instalar e executar

Precisa de Python 3 (testado com a versão 3.13) e de MySQL 8.0.16 ou superior (testado com a 8.0.46). O MySQL
Workbench é opcional.

### Arranque rápido no Windows

Instale e inicie o Docker Desktop, abra a pasta do projeto no Explorador de Ficheiros e execute `iniciar_windows.bat`.
O script inicia a base de dados e a aplicação, espera que estejam prontas e abre <http://127.0.0.1:5000> no navegador.
No primeiro arranque, o Docker precisa de transferir as imagens e pode demorar alguns minutos. As contas de demonstração
estão disponíveis no ecrã de entrada. Para parar a aplicação, execute `docker compose down` nessa pasta; os dados ficam
guardados no volume local do Docker.

Esta configuração é apenas para desenvolvimento local: usa contas de demonstração e não deve ser exposta à Internet.

1. Criar o ambiente virtual e instalar as dependências.

   Windows:

   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   Linux e macOS:

   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Criar a base de dados, de uma de duas maneiras. Em qualquer delas, a base de dados `gesrec` é apagada e criada de
   novo, com os dados de exemplo e a conta `gesrec_app`.

   - No MySQL Workbench: **File > Open SQL Script**, escolher `db/gesrec_schema.sql` e executar o script inteiro.
   - Na linha de comandos, com uma conta do MySQL que possa criar bases de dados e contas:

     ```
     set GESREC_ADMIN_USER=root
     set GESREC_ADMIN_PASSWORD=a-sua-palavra-passe
     python db/carregar_bd.py
     ```

     (No Linux e no macOS usa-se `export` em vez de `set`.)

3. Opcional: copiar `.env.example` para `.env` e ajustar a configuração. Sem `.env`, a aplicação usa valores de
   desenvolvimento.

4. Arrancar a aplicação e abrir <http://127.0.0.1:5000> no navegador:

   ```
   python run.py
   ```

### Contas de demonstração

A base de dados de exemplo tem estas contas, todas com a palavra-passe `GesRec2026!`:

| Utilizador | Perfil |
|---|---|
| `admin` | Administrador |
| `rmoreira`, `salmeida` | Técnico de Processo |
| `cpinto` | Aprovador (Qualidade) |
| `tcosta`, `irocha` | Operador |

Com `GESREC_DEMO=1` (que o `.env.example` traz), o ecrã de entrada lembra estas contas. Por omissão, não mostra nada.

As contas, a palavra-passe e a palavra-passe da conta `gesrec_app` do script existem só para experimentar. Numa
instalação real trocam-se todas, define-se `GESREC_SECRET_KEY`, liga-se a aplicação por HTTPS (`GESREC_HTTPS=1`) e deixa-se
`GESREC_DEMO` a 0.

### Configuração

Lida das variáveis de ambiente e, se existir, do ficheiro `.env`.

| Variável | Para quê | Por omissão |
|---|---|---|
| `GESREC_SECRET_KEY` | Chave que assina a sessão. Obrigatória com `GESREC_HTTPS=1`. | chave de desenvolvimento |
| `GESREC_DB_HOST`, `GESREC_DB_PORT` | Servidor MySQL. | `127.0.0.1`, `3306` |
| `GESREC_DB_USER`, `GESREC_DB_PASSWORD` | Conta da aplicação (privilégios mínimos). | `gesrec_app` e a palavra-passe do script |
| `GESREC_DB_NAME` | Nome da base de dados. | `gesrec` |
| `GESREC_HTTPS` | `1` quando há HTTPS: cookie só por canal cifrado e cabeçalho HSTS. | `0` |
| `GESREC_DEMO` | `1` mostra as contas de demonstração no ecrã de entrada. | `0` |
| `GESREC_SESSAO_MINUTOS` | Inatividade até a sessão terminar. | `30` |
| `GESREC_BLOQUEIO_TENTATIVAS`, `GESREC_BLOQUEIO_MINUTOS` | Tentativas falhadas até bloquear a conta e duração do bloqueio. | `5`, `15` |
| `GESREC_BCRYPT_ROUNDS` | Custo do resumo das palavras-passe. | `12` |
| `GESREC_ITENS_POR_PAGINA` | Linhas por página nas listas. | `15` |

## Testes

```
pip install -r requirements-dev.txt
set GESREC_ADMIN_USER=root
set GESREC_ADMIN_PASSWORD=a-sua-palavra-passe
python -m pytest tests -q
```

A conta definida em `GESREC_ADMIN_USER` cria as bases de dados de teste (`gesrec_teste` e `gesrec_teste_app`) e não
toca na base de dados `gesrec`. Os testes no navegador usam o Chrome (por omissão em `/usr/bin/google-chrome`; noutro
sítio, define-se `CHROME_PATH`). Sem o Playwright ou sem o Chrome, esses testes são ignorados.

O ficheiro `.github/workflows/testes.yml` corre os mesmos comandos no GitHub, com um MySQL de serviço.

## Voltar a gerar o que é gerado

| O quê | Comando |
|---|---|
| Capturas de ecrã (com a aplicação a correr) | `python scripts/capturar_ecras.py` |
| Wireframes | `python docs/mockups/gerar_mockups.py` |
| Diagramas | `python docs/diagramas/gerar_diagramas.py` |
| Medição de desempenho | `python scripts/medir_desempenho.py --json docs/desempenho/resultados.json` |
| Dados do relatório | `python docs/relatorio/extrair_dados.py` (com `--testes`, corre os testes e guarda o resultado) |
| Relatório em Word e em PDF | `node docs/relatorio/gerar_relatorio.js` |

As pastas `docs/mockups/`, `docs/diagramas/` e `docs/desempenho/` têm um `LEIAME.md` com os pormenores. Os diagramas precisam do Graphviz. O relatório precisa do Node.js, do
pacote `docx` (`npm install -g docx`, com `NODE_PATH` a apontar para `npm root -g`) e do LibreOffice, que faz o PDF.

## Controlo de versões

O ramo `main` só recebe trabalho por junção (`git merge --no-ff`) de ramos por tema: `feature/` para
funcionalidades, `correcao/` para correções e `docs/` para documentação. As versões entregues têm etiqueta (`v0.1.0`
a base de dados, `v0.2.0` a aplicação, `v1.0.0` a entrega do trabalho E2). O capítulo 9 do relatório explica o fluxo.
