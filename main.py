#!/usr/bin/env python3
"""CLI da linguagem Lumen.

Uso:
    python main.py                 # inicia o REPL interativo
    python main.py script.lum      # executa um arquivo .lum
    python main.py -c "print(1+1)" # executa código inline
"""

import sys
import argparse

from lumen import run_file, run_source
from lumen.repl import start_repl
from lumen.errors import LumenError


def main():
    parser = argparse.ArgumentParser(prog="lumen", description="Interpretador da linguagem Lumen")
    parser.add_argument("script", nargs="?", help="arquivo .lum a executar")
    parser.add_argument("-c", "--command", help="executa código Lumen fornecido inline")
    args = parser.parse_args()

    if args.command:
        try:
            run_source(args.command)
        except LumenError as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        return

    if args.script:
        try:
            run_file(args.script)
        except LumenError as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        except FileNotFoundError:
            print(f"Arquivo não encontrado: {args.script}", file=sys.stderr)
            sys.exit(1)
        return

    start_repl()


if __name__ == "__main__":
    main()
