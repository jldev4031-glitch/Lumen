"""Definições dos nós da Árvore de Sintaxe Abstrata (AST) de Lumen.

Usamos classes simples (dataclass-like, escritas à mão para clareza)
representando expressões e comandos (statements).
"""


class Node:
    """Classe base — cada nó guarda o token de referência para mensagens de erro."""
    pass


# ---------------- Expressões ----------------

class Literal(Node):
    def __init__(self, value):
        self.value = value


class ListLiteral(Node):
    def __init__(self, elements):
        self.elements = elements


class DictLiteral(Node):
    def __init__(self, pairs):
        self.pairs = pairs  # lista de (key_expr, value_expr)


class Interpolation(Node):
    def __init__(self, parts):
        self.parts = parts  # lista de ('text', str) | ('expr', Node)


class Variable(Node):
    def __init__(self, name_token):
        self.name = name_token


class Assign(Node):
    def __init__(self, name_token, value):
        self.name = name_token
        self.value = value


class CompoundAssign(Node):
    def __init__(self, name_token, op, value):
        self.name = name_token
        self.op = op
        self.value = value


class IndexGet(Node):
    def __init__(self, obj, index, bracket_token):
        self.obj = obj
        self.index = index
        self.token = bracket_token


class IndexSet(Node):
    def __init__(self, obj, index, value, bracket_token):
        self.obj = obj
        self.index = index
        self.value = value
        self.token = bracket_token


class Get(Node):
    """Acesso a propriedade: obj.name"""
    def __init__(self, obj, name_token):
        self.obj = obj
        self.name = name_token


class Set(Node):
    """Atribuição de propriedade: obj.name = value"""
    def __init__(self, obj, name_token, value):
        self.obj = obj
        self.name = name_token
        self.value = value


class This(Node):
    def __init__(self, token):
        self.token = token


class Super(Node):
    def __init__(self, token, method_token):
        self.token = token
        self.method = method_token


class BinaryOp(Node):
    def __init__(self, left, op_token, right):
        self.left = left
        self.op = op_token
        self.right = right


class LogicalOp(Node):
    def __init__(self, left, op_token, right):
        self.left = left
        self.op = op_token
        self.right = right


class UnaryOp(Node):
    def __init__(self, op_token, right):
        self.op = op_token
        self.right = right


class Ternary(Node):
    def __init__(self, condition, then_expr, else_expr):
        self.condition = condition
        self.then_expr = then_expr
        self.else_expr = else_expr


class Call(Node):
    def __init__(self, callee, paren_token, arguments):
        self.callee = callee
        self.paren = paren_token
        self.arguments = arguments


class Grouping(Node):
    def __init__(self, expression):
        self.expression = expression


class FunctionExpr(Node):
    def __init__(self, params, body, name=None):
        self.params = params      # lista de tokens (nomes)
        self.defaults = {}        # nome -> Node (valor default) opcional
        self.body = body          # lista de statements
        self.name = name


# ---------------- Statements ----------------

class ExpressionStmt(Node):
    def __init__(self, expression):
        self.expression = expression


class LetStmt(Node):
    def __init__(self, name_token, initializer):
        self.name = name_token
        self.initializer = initializer


class Block(Node):
    def __init__(self, statements):
        self.statements = statements


class If(Node):
    def __init__(self, condition, then_branch, else_branch):
        self.condition = condition
        self.then_branch = then_branch
        self.else_branch = else_branch


class While(Node):
    def __init__(self, condition, body):
        self.condition = condition
        self.body = body


class ForIn(Node):
    def __init__(self, var_token, iterable, body):
        self.var = var_token
        self.iterable = iterable
        self.body = body


class ForC(Node):
    """for (init; cond; incr) { ... } — estilo C, opcional."""
    def __init__(self, init, condition, increment, body):
        self.init = init
        self.condition = condition
        self.increment = increment
        self.body = body


class FunctionDecl(Node):
    def __init__(self, name_token, func_expr):
        self.name = name_token
        self.func = func_expr


class ReturnStmt(Node):
    def __init__(self, keyword_token, value):
        self.keyword = keyword_token
        self.value = value


class BreakStmt(Node):
    def __init__(self, token):
        self.token = token


class ContinueStmt(Node):
    def __init__(self, token):
        self.token = token


class ClassDecl(Node):
    def __init__(self, name_token, superclass, methods):
        self.name = name_token
        self.superclass = superclass  # Variable ou None
        self.methods = methods        # lista de FunctionDecl


class TryStmt(Node):
    def __init__(self, try_block, catch_var, catch_block, finally_block):
        self.try_block = try_block
        self.catch_var = catch_var
        self.catch_block = catch_block
        self.finally_block = finally_block


class ThrowStmt(Node):
    def __init__(self, keyword_token, value):
        self.keyword = keyword_token
        self.value = value
