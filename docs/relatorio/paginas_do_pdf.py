"""Escreve em JSON os títulos do PDF (marcadores) e a página de cada um. Serve para preencher o índice do relatório."""
import json
import re
import sys

from pypdf import PdfReader


def percorrer(itens, leitor, saida):
    for item in itens:
        if isinstance(item, list):
            percorrer(item, leitor, saida)
        else:
            saida.append({"titulo": re.sub(r"\s+", " ", item.title).strip(), "pagina": leitor.get_destination_page_number(item) + 1})


leitor = PdfReader(sys.argv[1])
resultado = []
percorrer(leitor.outline, leitor, resultado)
print(json.dumps(resultado, ensure_ascii=False))
