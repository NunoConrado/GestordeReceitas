# Mockups da GesRec

Wireframes de baixa fidelidade dos ecrãs principais, com o texto real da aplicação e anotações numeradas.

- `index.html`: galeria. Abra-a no navegador; cada cartão leva à página do ecrã, com a legenda das anotações,
  os casos de uso (UC), os requisitos (RF, RI, RS) e as regras de negócio (RN) a que o ecrã responde.
- `ecras/`: uma página HTML por ecrã (13 ecrãs, incluindo as duas vistas de tablet do Operador).
- `png/`: a imagem de cada ecrã, tal como entra no relatório.
- `wireframe.css`: o estilo dos wireframes (usa os tipos de letra que vêm com a aplicação em `gesrec/static/fonts/`).
- `gerar_mockups.py`: gera tudo isto. Para voltar a gerar: `python docs/mockups/gerar_mockups.py`
  (precisa do Playwright e do Chrome para os PNG; com `--sem-png` só escreve os HTML).

A aplicação em `gesrec/` é o protótipo funcional destes ecrãs. As capturas do protótipo em funcionamento
estão em `docs/capturas/`.
