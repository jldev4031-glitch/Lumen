"""Exceções usadas pelo interpretador e ferramentas de reporte de erro."""


class LumenError(Exception):
    """Classe base para todos os erros da linguagem Lumen."""


class LexError(LumenError):
    def __init__(self, message, line, col):
        super().__init__(f"[linha {line}:{col}] Erro léxico: {message}")
        self.line = line
        self.col = col


class ParseError(LumenError):
    def __init__(self, message, token=None):
        loc = f"[linha {token.line}] " if token is not None else ""
        super().__init__(f"{loc}Erro de sintaxe: {message}")
        self.token = token


class LumenRuntimeError(LumenError):
    def __init__(self, message, token=None):
        loc = f"[linha {token.line}] " if token is not None else ""
        super().__init__(f"{loc}Erro em tempo de execução: {message}")
        self.token = token


class LumenThrow(Exception):
    """Usada para implementar 'throw' definido pelo usuário (capturável por try/catch)."""

    def __init__(self, value):
        self.value = value
        super().__init__(str(value))


# --- Sinais de controle de fluxo (usam Exception internamente por simplicidade) ---

class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value
