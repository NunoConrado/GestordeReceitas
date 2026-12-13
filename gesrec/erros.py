"""Exceções da aplicação."""


class ErroRegra(Exception):
    """Erro de validação ou de regra de negócio, com mensagem pronta para mostrar."""

    def __init__(self, mensagem, campo=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.campo = campo


class ErroLinhas(ErroRegra):
    """Erros de validação por linha do editor de versões (um por parâmetro)."""

    def __init__(self, erros, valores):
        super().__init__("Há valores por corrigir. Os erros estão assinalados junto a cada parâmetro.")
        self.erros = erros      # {id_parametro: mensagem}
        self.valores = valores  # {id_parametro: {"nominal": ..., "min": ..., "max": ...}}


class NaoEncontrado(Exception):
    """O registo pedido não existe."""
