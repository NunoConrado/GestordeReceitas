# Medição de desempenho (RNF01 e RNF02)

`scripts/medir_desempenho.py` cria a base de dados `gesrec_perf` com o volume previsto no requisito RNF01
(mais de 10 000 versões de receita e mais de 100 000 execuções, a que juntou 300 000 registos de auditoria),
liga-se com a conta da aplicação (`gesrec_app`) e mede, sete vezes cada, as operações que a aplicação faz:
as funções da camada de serviços e as páginas completas (pedidas ao Flask com sessão iniciada).

- `resultados.txt`: o que o programa escreveu no ecrã.
- `resultados.json`: os mesmos números, para o relatório.

O que os números querem dizer:

- são tempos do servidor (consulta à base de dados e construção da página); não incluem a rede nem o desenho
  da página no navegador;
- foram medidos numa máquina pequena (2 processadores) com o MySQL e a aplicação no mesmo computador, pelo que
  num servidor normal se espera o mesmo ou melhor;
- um único utilizador de cada vez: não foi medido o comportamento com muitos utilizadores em simultâneo.

Para repetir:

```
export GESREC_ADMIN_USER=<utilizador com permissões de administração do MySQL>
export GESREC_ADMIN_PASSWORD=<palavra-passe>
python scripts/medir_desempenho.py --json docs/desempenho/resultados.json
```
