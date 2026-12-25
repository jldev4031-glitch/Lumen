"""REPL (Read-Eval-Print Loop) interativo para a linguagem Lumen."""

import sys

from .lexer import tokenize
from .parser import parse
from .interpreter import Interpreter
from .builtins import stringify
from .errors import LumenError
from . import ast_nodes as A


BANNER = r"""
  _
 | |   _   _ _ __ ___   ___ _ __
 | |  | | | | '_ ` _ \ / _ \ '_ \
 | |__| |_| | | | | | |  __/ | | |
 |_____\__,_|_| |_| |_|\___|_| |_|

 Lumen REPL v1.0.0 — digite 'sair()' ou Ctrl+D para encerrar.
"""


def start_repl():
    print(BANNER)
    interpreter = Interpreter()
    interpreter.globals.define("sair", _make_exit())

    buffer = ""
    while True:
        try:
            prompt = "lumen> " if not buffer else "   ... "
            line = input(prompt)
        except (EOFError, KeyboardInterrupt):
            print("\nAté logo!")
            break

        buffer += line + "\n"
        if _needs_more_input(buffer):
            continue

        source = buffer
        buffer = ""
        if not source.strip():
            continue

        try:
            tokens = tokenize(source)
            statements = parse(tokens)
            # Se for uma única expressão, mostra o valor (modo REPL amigável)
            if len(statements) == 1 and isinstance(statements[0], A.ExpressionStmt):
                value = interpreter.evaluate(statements[0].expression)
                if value is not None:
                    print(stringify(value))
            else:
                interpreter.interpret(statements)
        except LumenError as e:
            print(e)
        except RecursionError:
            print("Erro: recursão máxima excedida.")


def _needs_more_input(source: str) -> bool:
    depth = 0
    in_string = False
    i = 0
    while i < len(source):
        c = source[i]
        if in_string:
            if c == "\\":
                i += 1
            elif c == '"':
                in_string = False
        else:
            if c == '"':
                in_string = True
            elif c in "({[":
                depth += 1
            elif c in ")}]":
                depth -= 1
        i += 1
    return depth > 0 or in_string


def _make_exit():
    from .objects import NativeFunction

    def _exit(interp, args):
        print("Até logo!")
        sys.exit(0)

    return NativeFunction("sair", 0, _exit)


if __name__ == "__main__":
    start_repl()
