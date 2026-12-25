"""Parser recursivo-descendente: converte tokens em AST.

Precedência de operadores (do menor para o maior):
  atribuição
  ternário (?:)
  or
  and
  igualdade (== !=)
  comparação (< <= > >=)
  soma (+ -)
  produto (* / %)
  potência (**)
  unário (not, -)
  chamada / índice / propriedade
  primário
"""

from .tokens import TokenType as T
from .errors import ParseError
from . import ast_nodes as A


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ---------- utilidades ----------
    def _peek(self):
        return self.tokens[self.pos]

    def _previous(self):
        return self.tokens[self.pos - 1]

    def _at_end(self):
        return self._peek().type == T.EOF

    def _advance(self):
        if not self._at_end():
            self.pos += 1
        return self._previous()

    def _check(self, type_):
        if self._at_end():
            return type_ == T.EOF
        return self._peek().type == type_

    def _match(self, *types):
        for t in types:
            if self._check(t):
                self._advance()
                return True
        return False

    def _consume(self, type_, message):
        if self._check(type_):
            return self._advance()
        raise ParseError(message, self._peek())

    def _skip_terminators(self):
        while self._match(T.SEMICOLON):
            pass

    # ---------- ponto de entrada ----------
    def parse(self):
        statements = []
        self._skip_terminators()
        while not self._at_end():
            statements.append(self._declaration())
            self._skip_terminators()
        return statements

    # ---------- declarações ----------
    def _declaration(self):
        if self._match(T.LET):
            return self._let_declaration()
        if self._check(T.FN) and self.tokens[self.pos + 1].type == T.IDENTIFIER:
            self._advance()
            return self._function_declaration("função")
        if self._match(T.CLASS):
            return self._class_declaration()
        return self._statement()

    def _let_declaration(self):
        name = self._consume(T.IDENTIFIER, "Esperado nome de variável após 'let'.")
        initializer = None
        if self._match(T.ASSIGN):
            initializer = self._expression()
        self._skip_terminators()
        return A.LetStmt(name, initializer)

    def _function_declaration(self, kind):
        name = self._consume(T.IDENTIFIER, f"Esperado nome de {kind}.")
        func = self._function_body(name.lexeme)
        return A.FunctionDecl(name, func)

    def _function_body(self, name=None):
        self._consume(T.LPAREN, "Esperado '(' após nome da função.")
        params = []
        defaults = {}
        if not self._check(T.RPAREN):
            while True:
                p = self._consume(T.IDENTIFIER, "Esperado nome de parâmetro.")
                params.append(p)
                if self._match(T.ASSIGN):
                    defaults[p.lexeme] = self._expression()
                if not self._match(T.COMMA):
                    break
        self._consume(T.RPAREN, "Esperado ')' após parâmetros.")
        self._consume(T.LBRACE, "Esperado '{' antes do corpo da função.")
        body = self._block()
        fn = A.FunctionExpr(params, body, name)
        fn.defaults = defaults
        return fn

    def _class_declaration(self):
        name = self._consume(T.IDENTIFIER, "Esperado nome da classe.")
        superclass = None
        if self._match(T.LT):
            self._consume(T.IDENTIFIER, "Esperado nome da superclasse.")
            superclass = A.Variable(self._previous())
        self._consume(T.LBRACE, "Esperado '{' antes do corpo da classe.")
        methods = []
        self._skip_terminators()
        while not self._check(T.RBRACE) and not self._at_end():
            self._match(T.FN)
            methods.append(self._function_declaration("método"))
            self._skip_terminators()
        self._consume(T.RBRACE, "Esperado '}' após corpo da classe.")
        return A.ClassDecl(name, superclass, methods)

    # ---------- statements ----------
    def _statement(self):
        if self._match(T.IF):
            return self._if_statement()
        if self._match(T.WHILE):
            return self._while_statement()
        if self._match(T.FOR):
            return self._for_statement()
        if self._match(T.RETURN):
            return self._return_statement()
        if self._match(T.BREAK):
            tok = self._previous()
            self._skip_terminators()
            return A.BreakStmt(tok)
        if self._match(T.CONTINUE):
            tok = self._previous()
            self._skip_terminators()
            return A.ContinueStmt(tok)
        if self._match(T.TRY):
            return self._try_statement()
        if self._match(T.THROW):
            return self._throw_statement()
        if self._match(T.LBRACE):
            return A.Block(self._block())
        return self._expression_statement()

    def _block(self):
        statements = []
        self._skip_terminators()
        while not self._check(T.RBRACE) and not self._at_end():
            statements.append(self._declaration())
            self._skip_terminators()
        self._consume(T.RBRACE, "Esperado '}' para fechar o bloco.")
        return statements

    def _if_statement(self):
        self._consume(T.LPAREN, "Esperado '(' após 'if'.")
        condition = self._expression()
        self._consume(T.RPAREN, "Esperado ')' após condição.")
        self._consume(T.LBRACE, "Esperado '{' para o bloco 'if'.")
        then_branch = A.Block(self._block())
        else_branch = None
        self._skip_terminators()
        if self._match(T.ELSE):
            if self._match(T.IF):
                else_branch = self._if_statement()
            else:
                self._consume(T.LBRACE, "Esperado '{' para o bloco 'else'.")
                else_branch = A.Block(self._block())
        return A.If(condition, then_branch, else_branch)

    def _while_statement(self):
        self._consume(T.LPAREN, "Esperado '(' após 'while'.")
        condition = self._expression()
        self._consume(T.RPAREN, "Esperado ')' após condição.")
        self._consume(T.LBRACE, "Esperado '{' para o corpo do 'while'.")
        body = A.Block(self._block())
        return A.While(condition, body)

    def _for_statement(self):
        self._consume(T.LPAREN, "Esperado '(' após 'for'.")
        # for (x in iterable) { ... }
        if self._check(T.IDENTIFIER) and self.tokens[self.pos + 1].type == T.IN:
            var = self._advance()
            self._advance()  # 'in'
            iterable = self._expression()
            self._consume(T.RPAREN, "Esperado ')' após iterável.")
            self._consume(T.LBRACE, "Esperado '{' para o corpo do 'for'.")
            body = A.Block(self._block())
            return A.ForIn(var, iterable, body)
        # for (init; cond; incr) { ... } — estilo C
        init = None
        if self._match(T.SEMICOLON):
            init = None
        elif self._match(T.LET):
            init = self._let_declaration()
        else:
            init = self._expression_statement()
        condition = None
        if not self._check(T.SEMICOLON):
            condition = self._expression()
        self._consume(T.SEMICOLON, "Esperado ';' após condição do 'for'.")
        increment = None
        if not self._check(T.RPAREN):
            increment = self._expression()
        self._consume(T.RPAREN, "Esperado ')' após cláusulas do 'for'.")
        self._consume(T.LBRACE, "Esperado '{' para o corpo do 'for'.")
        body = A.Block(self._block())
        return A.ForC(init, condition, increment, body)

    def _return_statement(self):
        keyword = self._previous()
        value = None
        if not self._check(T.SEMICOLON) and not self._check(T.RBRACE) and not self._at_end():
            value = self._expression()
        self._skip_terminators()
        return A.ReturnStmt(keyword, value)

    def _try_statement(self):
        self._consume(T.LBRACE, "Esperado '{' após 'try'.")
        try_block = A.Block(self._block())
        self._skip_terminators()
        catch_var = None
        catch_block = None
        finally_block = None
        if self._match(T.CATCH):
            if self._match(T.LPAREN):
                catch_var = self._consume(T.IDENTIFIER, "Esperado nome da variável de erro.")
                self._consume(T.RPAREN, "Esperado ')' após variável de erro.")
            self._consume(T.LBRACE, "Esperado '{' após 'catch'.")
            catch_block = A.Block(self._block())
        self._skip_terminators()
        if self._match(T.FINALLY):
            self._consume(T.LBRACE, "Esperado '{' após 'finally'.")
            finally_block = A.Block(self._block())
        return A.TryStmt(try_block, catch_var, catch_block, finally_block)

    def _throw_statement(self):
        keyword = self._previous()
        value = self._expression()
        self._skip_terminators()
        return A.ThrowStmt(keyword, value)

    def _expression_statement(self):
        expr = self._expression()
        self._skip_terminators()
        return A.ExpressionStmt(expr)

    # ---------- expressões ----------
    def _expression(self):
        return self._assignment()

    def _assignment(self):
        expr = self._ternary()

        if self._match(T.ASSIGN):
            equals = self._previous()
            value = self._assignment()
            if isinstance(expr, A.Variable):
                return A.Assign(expr.name, value)
            if isinstance(expr, A.Get):
                return A.Set(expr.obj, expr.name, value)
            if isinstance(expr, A.IndexGet):
                return A.IndexSet(expr.obj, expr.index, value, expr.token)
            raise ParseError("Alvo de atribuição inválido.", equals)

        if self._match(T.PLUS_ASSIGN, T.MINUS_ASSIGN, T.STAR_ASSIGN, T.SLASH_ASSIGN):
            op = self._previous()
            value = self._assignment()
            if isinstance(expr, A.Variable):
                return A.CompoundAssign(expr.name, op, value)
            raise ParseError("Alvo de atribuição composta inválido.", op)

        return expr

    def _ternary(self):
        expr = self._or()
        if self._match(T.QUESTION):
            then_expr = self._expression()
            self._consume(T.COLON, "Esperado ':' no operador ternário.")
            else_expr = self._expression()
            return A.Ternary(expr, then_expr, else_expr)
        return expr

    def _or(self):
        expr = self._and()
        while self._match(T.OR):
            op = self._previous()
            right = self._and()
            expr = A.LogicalOp(expr, op, right)
        return expr

    def _and(self):
        expr = self._equality()
        while self._match(T.AND):
            op = self._previous()
            right = self._equality()
            expr = A.LogicalOp(expr, op, right)
        return expr

    def _equality(self):
        expr = self._comparison()
        while self._match(T.EQ, T.NEQ):
            op = self._previous()
            right = self._comparison()
            expr = A.BinaryOp(expr, op, right)
        return expr

    def _comparison(self):
        expr = self._term()
        while self._match(T.LT, T.LTE, T.GT, T.GTE):
            op = self._previous()
            right = self._term()
            expr = A.BinaryOp(expr, op, right)
        return expr

    def _term(self):
        expr = self._factor()
        while self._match(T.PLUS, T.MINUS):
            op = self._previous()
            right = self._factor()
            expr = A.BinaryOp(expr, op, right)
        return expr

    def _factor(self):
        expr = self._power()
        while self._match(T.STAR, T.SLASH, T.PERCENT):
            op = self._previous()
            right = self._power()
            expr = A.BinaryOp(expr, op, right)
        return expr

    def _power(self):
        expr = self._unary()
        if self._match(T.STAR_STAR):
            op = self._previous()
            right = self._power()  # associatividade à direita
            expr = A.BinaryOp(expr, op, right)
        return expr

    def _unary(self):
        if self._match(T.NOT, T.MINUS):
            op = self._previous()
            right = self._unary()
            return A.UnaryOp(op, right)
        return self._call()

    def _call(self):
        expr = self._primary()
        while True:
            if self._match(T.LPAREN):
                expr = self._finish_call(expr)
            elif self._match(T.DOT):
                name = self._consume(T.IDENTIFIER, "Esperado nome de propriedade após '.'.")
                expr = A.Get(expr, name)
            elif self._match(T.LBRACKET):
                bracket = self._previous()
                index = self._expression()
                self._consume(T.RBRACKET, "Esperado ']' após índice.")
                expr = A.IndexGet(expr, index, bracket)
            else:
                break
        return expr

    def _finish_call(self, callee):
        paren = self._previous()
        args = []
        if not self._check(T.RPAREN):
            while True:
                args.append(self._expression())
                if not self._match(T.COMMA):
                    break
        self._consume(T.RPAREN, "Esperado ')' após argumentos.")
        return A.Call(callee, paren, args)

    def _primary(self):
        if self._match(T.FALSE):
            return A.Literal(False)
        if self._match(T.TRUE):
            return A.Literal(True)
        if self._match(T.NIL):
            return A.Literal(None)
        if self._match(T.NUMBER, T.STRING):
            return A.Literal(self._previous().literal)
        if self._match(T.INTERP_STRING):
            parts = []
            for kind, content in self._previous().literal:
                if kind == "text":
                    parts.append(("text", content))
                else:
                    from .lexer import tokenize
                    sub_tokens = tokenize(content)
                    sub_expr = Parser(sub_tokens)._expression()
                    parts.append(("expr", sub_expr))
            return A.Interpolation(parts)
        if self._match(T.THIS):
            return A.This(self._previous())
        if self._match(T.SUPER):
            keyword = self._previous()
            self._consume(T.DOT, "Esperado '.' após 'super'.")
            method = self._consume(T.IDENTIFIER, "Esperado nome do método após 'super.'.")
            return A.Super(keyword, method)
        if self._match(T.IDENTIFIER):
            return A.Variable(self._previous())
        if self._match(T.FN):
            return self._function_body(None)
        if self._match(T.LPAREN):
            expr = self._expression()
            self._consume(T.RPAREN, "Esperado ')' após expressão.")
            return A.Grouping(expr)
        if self._match(T.LBRACKET):
            elements = []
            self._skip_terminators()
            if not self._check(T.RBRACKET):
                while True:
                    self._skip_terminators()
                    elements.append(self._expression())
                    self._skip_terminators()
                    if not self._match(T.COMMA):
                        break
                    self._skip_terminators()
                    if self._check(T.RBRACKET):
                        break
            self._skip_terminators()
            self._consume(T.RBRACKET, "Esperado ']' para fechar lista.")
            return A.ListLiteral(elements)
        if self._match(T.LBRACE):
            pairs = []
            self._skip_terminators()
            if not self._check(T.RBRACE):
                while True:
                    self._skip_terminators()
                    key = self._expression()
                    self._consume(T.COLON, "Esperado ':' em par chave-valor.")
                    value = self._expression()
                    pairs.append((key, value))
                    self._skip_terminators()
                    if not self._match(T.COMMA):
                        break
            self._skip_terminators()
            self._consume(T.RBRACE, "Esperado '}' para fechar dicionário.")
            return A.DictLiteral(pairs)

        raise ParseError(f"Token inesperado: {self._peek().lexeme!r}", self._peek())


def parse(tokens):
    return Parser(tokens).parse()
