# Diagramas do GesRec

Tudo aqui é gerado por script, para que os desenhos acompanhem o código e o esquema SQL.

| Ficheiro | O que mostra |
|---|---|
| `saida/casos-de-uso-1` | Casos de uso: receitas, versões e aprovação (UC03 a UC10 e UC13) |
| `saida/casos-de-uso-2` | Casos de uso: acessos, produção e consulta (UC01, UC02, UC11, UC12, UC14, UC15) |
| `saida/processo-aprovacao` | Processo de negócio com pistas: definir, aprovar e rejeitar uma versão |
| `saida/processo-producao` | Processo de negócio com pistas: atribuir, produzir e rastrear |
| `saida/classes` | Diagrama de classes (nove classes, duas classes de associação, quatro enumerações) |
| `saida/er` | Modelo de dados (nove tabelas, duas ligações N:N) |
| `saida/estados-versao` | Estados da versão de receita (RN01) |
| `saida/estados-lote-atribuicao` | Estados do lote e da atribuição |

Cada desenho existe em SVG (vetorial) e em PNG. Os que usam Graphviz têm também o ficheiro `.dot`.

## Como voltar a gerar

```
python docs/diagramas/gerar_diagramas.py
```

Precisa do Graphviz (`dot` e `neato`) e do `rsvg-convert`. O tipo de letra usado é o Carlito
(se não existir, o Graphviz e o rsvg usam outro e as caixas podem ficar com tamanhos ligeiramente diferentes).

- `svgkit.py`: pequena biblioteca que desenha os casos de uso e os fluxos com pistas em SVG.
- `uml_dot.py` e `modelo_dot.py`: escrevem em Graphviz as classes UML, as tabelas e os estados.
  O diagrama de classes e o modelo de dados usam posições fixas (`neato`) para caberem numa página.
- `gerar_diagramas.py`: corre tudo e escreve em `saida/`.

As tabelas do modelo de dados têm de coincidir com `db/gesrec_schema.sql`. Se o esquema mudar, atualize `TABELAS`
e `LIGACOES_ER` em `modelo_dot.py`.
