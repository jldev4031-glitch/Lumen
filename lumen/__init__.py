"""Lumen - uma linguagem de programação interpretada, escrita em Python puro."""

from .lexer import tokenize
from .parser import parse
from .interpreter import Interpreter
from .errors import LumenError, LexError, ParseError, LumenRuntimeError

__version__ = "1.0.0"
__all__ = [
    "tokenize", "parse", "Interpreter",
    "LumenError", "LexError", "ParseError", "LumenRuntimeError",
    "run_source", "run_file",
]


def run_source(source: str, interpreter: Interpreter = None):
    """Executa uma string de código Lumen. Retorna o interpretador usado."""
    if interpreter is None:
        interpreter = Interpreter()
    tokens = tokenize(source)
    statements = parse(tokens)
    interpreter.interpret(statements)
    return interpreter


def run_file(path: str, interpreter: Interpreter = None):
    with open(path, "r", encoding="utf-8") as f:
        source = f.read()
    return run_source(source, interpreter)
