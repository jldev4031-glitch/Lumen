"""Ambiente de variáveis com suporte a escopos aninhados (closures)."""

from .errors import LumenRuntimeError


class Environment:
    __slots__ = ("values", "parent")

    def __init__(self, parent=None):
        self.values = {}
        self.parent = parent

    def define(self, name, value):
        self.values[name] = value

    def get(self, name_token):
        name = name_token.lexeme if hasattr(name_token, "lexeme") else name_token
        env = self
        while env is not None:
            if name in env.values:
                return env.values[name]
            env = env.parent
        raise LumenRuntimeError(f"Variável não definida '{name}'.", name_token if hasattr(name_token, "lexeme") else None)

    def assign(self, name_token, value):
        name = name_token.lexeme if hasattr(name_token, "lexeme") else name_token
        env = self
        while env is not None:
            if name in env.values:
                env.values[name] = value
                return
            env = env.parent
        raise LumenRuntimeError(f"Variável não definida '{name}'.", name_token if hasattr(name_token, "lexeme") else None)

    def has(self, name):
        env = self
        while env is not None:
            if name in env.values:
                return True
            env = env.parent
        return False
