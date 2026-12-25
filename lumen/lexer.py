"""Analisador léxico (lexer) da linguagem Lumen.

Converte código-fonte em uma lista de tokens, incluindo suporte para
strings com interpolação (`"olá ${nome}!"`), comentários (# e /* */),
números inteiros/decimais e todos os operadores da linguagem.
"""

from .tokens import Token, TokenType, KEYWORDS
from .errors import LexError

_SIMPLE_TOKENS = {
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    ",": TokenType.COMMA,
    ".": TokenType.DOT,
    ":": TokenType.COLON,
    ";": TokenType.SEMICOLON,
    "?": TokenType.QUESTION,
}


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.tokens = []
        self.start = 0
        self.current = 0
        self.line = 1
        self.col = 1
        self.start_col = 1

    # ---------- utilidades de leitura ----------
    def _at_end(self):
        return self.current >= len(self.source)

    def _advance(self):
        c = self.source[self.current]
        self.current += 1
        if c == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return c

    def _peek(self, offset=0):
        idx = self.current + offset
        if idx >= len(self.source):
            return "\0"
        return self.source[idx]

    def _match(self, expected):
        if self._at_end() or self.source[self.current] != expected:
            return False
        self._advance()
        return True

    def _add(self, type_, literal=None):
        text = self.source[self.start:self.current]
        self.tokens.append(Token(type_, text, literal, self.line, self.start_col))

    # ---------- ponto de entrada ----------
    def scan_tokens(self):
        while not self._at_end():
            self.start = self.current
            self.start_col = self.col
            self._scan_token()
        self.tokens.append(Token(TokenType.EOF, "", None, self.line, self.col))
        return self.tokens

    def _scan_token(self):
        c = self._advance()

        if c in " \r\t":
            return
        if c == "\n":
            return

        if c == "#":
            while self._peek() != "\n" and not self._at_end():
                self._advance()
            return

        if c == "/" and self._peek() == "*":
            self._advance()
            while not (self._peek() == "*" and self._peek(1) == "/") and not self._at_end():
                self._advance()
            if self._at_end():
                raise LexError("comentário de bloco não terminado", self.line, self.col)
            self._advance()
            self._advance()
            return

        if c == '"':
            self._scan_string()
            return

        if c.isdigit():
            self._scan_number()
            return

        if c.isalpha() or c == "_":
            self._scan_identifier()
            return

        if c in _SIMPLE_TOKENS:
            self._add(_SIMPLE_TOKENS[c])
            return

        if c == "+":
            self._add(TokenType.PLUS_ASSIGN if self._match("=") else TokenType.PLUS)
            return
        if c == "-":
            if self._match("="):
                self._add(TokenType.MINUS_ASSIGN)
            elif self._match(">"):
                self._add(TokenType.ARROW)
            else:
                self._add(TokenType.MINUS)
            return
        if c == "*":
            if self._match("*"):
                self._add(TokenType.STAR_STAR)
            elif self._match("="):
                self._add(TokenType.STAR_ASSIGN)
            else:
                self._add(TokenType.STAR)
            return
        if c == "/":
            self._add(TokenType.SLASH_ASSIGN if self._match("=") else TokenType.SLASH)
            return
        if c == "%":
            self._add(TokenType.PERCENT)
            return
        if c == "=":
            if self._match("="):
                self._add(TokenType.EQ)
            elif self._match(">"):
                self._add(TokenType.ARROW)
            else:
                self._add(TokenType.ASSIGN)
            return
        if c == "!":
            if self._match("="):
                self._add(TokenType.NEQ)
            else:
                raise LexError("caractere inesperado '!'; use 'not'", self.line, self.col)
            return
        if c == "<":
            self._add(TokenType.LTE if self._match("=") else TokenType.LT)
            return
        if c == ">":
            self._add(TokenType.GTE if self._match("=") else TokenType.GT)
            return

        raise LexError(f"caractere inesperado {c!r}", self.line, self.col)

    # ---------- literais ----------
    def _scan_string(self):
        """Escaneia uma string, produzindo INTERP_STRING quando há ${...}."""
        parts = []          # lista de ('text', str) ou ('expr', str_do_codigo)
        buf = []

        while self._peek() != '"' and not self._at_end():
            c = self._advance()
            if c == "\\":
                nxt = self._advance()
                escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "$": "$"}
                buf.append(escapes.get(nxt, nxt))
            elif c == "$" and self._peek() == "{":
                self._advance()  # consume '{'
                if buf:
                    parts.append(("text", "".join(buf)))
                    buf = []
                expr_buf = []
                depth = 1
                while depth > 0:
                    if self._at_end():
                        raise LexError("interpolação não terminada", self.line, self.col)
                    ch = self._advance()
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    expr_buf.append(ch)
                parts.append(("expr", "".join(expr_buf)))
            else:
                buf.append(c)

        if self._at_end():
            raise LexError("string não terminada", self.line, self.col)

        self._advance()  # closing quote
        if buf:
            parts.append(("text", "".join(buf)))

        if len(parts) == 1 and parts[0][0] == "text":
            self._add(TokenType.STRING, parts[0][1])
        elif not parts:
            self._add(TokenType.STRING, "")
        else:
            self._add(TokenType.INTERP_STRING, parts)

    def _scan_number(self):
        while self._peek().isdigit():
            self._advance()
        is_float = False
        if self._peek() == "." and self._peek(1).isdigit():
            is_float = True
            self._advance()
            while self._peek().isdigit():
                self._advance()
        if self._peek() in ("e", "E") and (self._peek(1).isdigit() or (self._peek(1) in "+-" and self._peek(2).isdigit())):
            is_float = True
            self._advance()
            if self._peek() in "+-":
                self._advance()
            while self._peek().isdigit():
                self._advance()
        text = self.source[self.start:self.current]
        value = float(text) if is_float else int(text)
        self._add(TokenType.NUMBER, value)

    def _scan_identifier(self):
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        text = self.source[self.start:self.current]
        type_ = KEYWORDS.get(text, TokenType.IDENTIFIER)
        self._add(type_)


def tokenize(source: str):
    return Lexer(source).scan_tokens()
