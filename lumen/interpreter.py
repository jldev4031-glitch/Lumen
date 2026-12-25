"""Interpretador tree-walking da linguagem Lumen."""

from .tokens import TokenType as T
from . import ast_nodes as A
from .environment import Environment
from .objects import LumenFunction, LumenClass, LumenInstance, LumenCallable, LumenModule
from .errors import (
    LumenRuntimeError, LumenThrow, BreakSignal, ContinueSignal, ReturnSignal,
)
from .builtins import make_globals, stringify, type_name


class Interpreter:
    def __init__(self):
        self.globals = make_globals(self)
        self.environment = self.globals

    # ---------- API pública ----------
    def interpret(self, statements):
        try:
            for stmt in statements:
                self.execute(stmt)
        except LumenRuntimeError as e:
            print(f"Erro: {e}")
        except LumenThrow as e:
            print(f"Exceção não capturada: {stringify(e.value)}")

    def call_function(self, callee, arguments):
        """Usado por built-ins como map/filter/reduce para chamar funções Lumen."""
        if isinstance(callee, LumenCallable):
            return callee.call(self, arguments)
        raise LumenRuntimeError(f"'{type_name(callee)}' não é chamável.")

    # ---------- execução de statements ----------
    def execute(self, stmt):
        method = getattr(self, f"_exec_{type(stmt).__name__}")
        return method(stmt)

    def execute_block(self, statements, env):
        previous = self.environment
        try:
            self.environment = env
            for stmt in statements:
                self.execute(stmt)
        finally:
            self.environment = previous

    def _exec_ExpressionStmt(self, stmt):
        self.evaluate(stmt.expression)

    def _exec_LetStmt(self, stmt):
        value = self.evaluate(stmt.initializer) if stmt.initializer is not None else None
        self.environment.define(stmt.name.lexeme, value)

    def _exec_Block(self, stmt):
        self.execute_block(stmt.statements, Environment(self.environment))

    def _exec_If(self, stmt):
        if self.is_truthy(self.evaluate(stmt.condition)):
            self.execute(stmt.then_branch)
        elif stmt.else_branch is not None:
            self.execute(stmt.else_branch)

    def _exec_While(self, stmt):
        while self.is_truthy(self.evaluate(stmt.condition)):
            try:
                self.execute(stmt.body)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def _exec_ForIn(self, stmt):
        iterable = self.evaluate(stmt.iterable)
        if isinstance(iterable, dict):
            items = list(iterable.keys())
        elif isinstance(iterable, (list, str)):
            items = iterable
        else:
            raise LumenRuntimeError(f"'{type_name(iterable)}' não é iterável.", stmt.var)
        for item in items:
            env = Environment(self.environment)
            env.define(stmt.var.lexeme, item)
            try:
                self.execute_block(stmt.body.statements, env)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def _exec_ForC(self, stmt):
        env = Environment(self.environment)
        previous = self.environment
        try:
            self.environment = env
            if stmt.init is not None:
                self.execute(stmt.init)
            while stmt.condition is None or self.is_truthy(self.evaluate(stmt.condition)):
                try:
                    self.execute(stmt.body)
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                if stmt.increment is not None:
                    self.evaluate(stmt.increment)
        finally:
            self.environment = previous

    def _exec_FunctionDecl(self, stmt):
        func = LumenFunction(stmt.func, self.environment)
        self.environment.define(stmt.name.lexeme, func)

    def _exec_ReturnStmt(self, stmt):
        value = self.evaluate(stmt.value) if stmt.value is not None else None
        raise ReturnSignal(value)

    def _exec_BreakStmt(self, stmt):
        raise BreakSignal()

    def _exec_ContinueStmt(self, stmt):
        raise ContinueSignal()

    def _exec_ClassDecl(self, stmt):
        superclass = None
        if stmt.superclass is not None:
            superclass = self.evaluate(stmt.superclass)
            if not isinstance(superclass, LumenClass):
                raise LumenRuntimeError("Superclasse deve ser uma classe.", stmt.superclass.name)

        self.environment.define(stmt.name.lexeme, None)

        env = self.environment
        if superclass is not None:
            env = Environment(self.environment)
            env.define("super", superclass)

        methods = {}
        for m in stmt.methods:
            fn = LumenFunction(m.func, env, is_initializer=(m.name.lexeme == "init"))
            methods[m.name.lexeme] = fn

        klass = LumenClass(stmt.name.lexeme, superclass, methods)
        self.environment.assign(stmt.name, klass)

    def _exec_TryStmt(self, stmt):
        try:
            try:
                self.execute(stmt.try_block)
            except (LumenThrow, LumenRuntimeError) as e:
                if stmt.catch_block is not None:
                    env = Environment(self.environment)
                    if stmt.catch_var is not None:
                        value = e.value if isinstance(e, LumenThrow) else str(e)
                        env.define(stmt.catch_var.lexeme, value)
                    self.execute_block(stmt.catch_block.statements, env)
                else:
                    raise
        finally:
            if stmt.finally_block is not None:
                self.execute(stmt.finally_block)

    def _exec_ThrowStmt(self, stmt):
        value = self.evaluate(stmt.value)
        raise LumenThrow(value)

    # ---------- avaliação de expressões ----------
    def evaluate(self, expr):
        method = getattr(self, f"_eval_{type(expr).__name__}")
        return method(expr)

    def _eval_Literal(self, expr):
        return expr.value

    def _eval_ListLiteral(self, expr):
        return [self.evaluate(e) for e in expr.elements]

    def _eval_DictLiteral(self, expr):
        result = {}
        for k, v in expr.pairs:
            result[self.evaluate(k)] = self.evaluate(v)
        return result

    def _eval_Interpolation(self, expr):
        out = []
        for kind, content in expr.parts:
            if kind == "text":
                out.append(content)
            else:
                out.append(stringify(self.evaluate(content)))
        return "".join(out)

    def _eval_Grouping(self, expr):
        return self.evaluate(expr.expression)

    def _eval_Variable(self, expr):
        return self.environment.get(expr.name)

    def _eval_Assign(self, expr):
        value = self.evaluate(expr.value)
        self.environment.assign(expr.name, value)
        return value

    def _eval_CompoundAssign(self, expr):
        current = self.environment.get(expr.name)
        rhs = self.evaluate(expr.value)
        op_map = {
            T.PLUS_ASSIGN: T.PLUS, T.MINUS_ASSIGN: T.MINUS,
            T.STAR_ASSIGN: T.STAR, T.SLASH_ASSIGN: T.SLASH,
        }
        new_value = self._apply_binary(op_map[expr.op.type], current, rhs, expr.op)
        self.environment.assign(expr.name, new_value)
        return new_value

    def _eval_IndexGet(self, expr):
        obj = self.evaluate(expr.obj)
        index = self.evaluate(expr.index)
        try:
            if isinstance(obj, (list, str)):
                return obj[int(index)]
            if isinstance(obj, dict):
                if index not in obj:
                    raise LumenRuntimeError(f"Chave não encontrada: {stringify(index)}", expr.token)
                return obj[index]
        except IndexError:
            raise LumenRuntimeError(f"Índice fora dos limites: {index}", expr.token)
        raise LumenRuntimeError(f"'{type_name(obj)}' não suporta indexação.", expr.token)

    def _eval_IndexSet(self, expr):
        obj = self.evaluate(expr.obj)
        index = self.evaluate(expr.index)
        value = self.evaluate(expr.value)
        if isinstance(obj, list):
            i = int(index)
            if i == len(obj):
                obj.append(value)
            else:
                try:
                    obj[i] = value
                except IndexError:
                    raise LumenRuntimeError(f"Índice fora dos limites: {i}", expr.token)
        elif isinstance(obj, dict):
            obj[index] = value
        else:
            raise LumenRuntimeError(f"'{type_name(obj)}' não suporta atribuição indexada.", expr.token)
        return value

    def _eval_Get(self, expr):
        obj = self.evaluate(expr.obj)
        if isinstance(obj, LumenInstance):
            return obj.get(expr.name)
        if isinstance(obj, LumenModule):
            return obj.get(expr.name)
        if isinstance(obj, LumenClass):
            method = obj.find_method(expr.name.lexeme)
            if method:
                return method
        raise LumenRuntimeError(f"'{type_name(obj)}' não possui propriedades.", expr.name)

    def _eval_Set(self, expr):
        obj = self.evaluate(expr.obj)
        if not isinstance(obj, LumenInstance):
            raise LumenRuntimeError("Somente instâncias possuem campos.", expr.name)
        value = self.evaluate(expr.value)
        obj.set(expr.name, value)
        return value

    def _eval_This(self, expr):
        return self.environment.get(expr.token)

    def _eval_Super(self, expr):
        superclass = self.environment.get("super")
        instance = self.environment.get("this")
        method = superclass.find_method(expr.method.lexeme)
        if method is None:
            raise LumenRuntimeError(f"Método indefinido '{expr.method.lexeme}'.", expr.method)
        return method.bind(instance)

    def _eval_UnaryOp(self, expr):
        right = self.evaluate(expr.right)
        if expr.op.type == T.MINUS:
            self._check_number(right, expr.op)
            return -right
        if expr.op.type == T.NOT:
            return not self.is_truthy(right)
        raise LumenRuntimeError("Operador unário desconhecido.", expr.op)

    def _eval_LogicalOp(self, expr):
        left = self.evaluate(expr.left)
        if expr.op.type == T.OR:
            if self.is_truthy(left):
                return left
        else:  # AND
            if not self.is_truthy(left):
                return left
        return self.evaluate(expr.right)

    def _eval_Ternary(self, expr):
        if self.is_truthy(self.evaluate(expr.condition)):
            return self.evaluate(expr.then_expr)
        return self.evaluate(expr.else_expr)

    def _eval_BinaryOp(self, expr):
        left = self.evaluate(expr.left)
        right = self.evaluate(expr.right)
        return self._apply_binary(expr.op.type, left, right, expr.op)

    def _apply_binary(self, op_type, left, right, op_token):
        if op_type == T.PLUS:
            if isinstance(left, str) or isinstance(right, str):
                return stringify(left) + stringify(right)
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            self._check_numbers(left, right, op_token)
            return left + right
        if op_type == T.MINUS:
            self._check_numbers(left, right, op_token)
            return left - right
        if op_type == T.STAR:
            if isinstance(left, str) and isinstance(right, (int, float)):
                return left * int(right)
            if isinstance(left, list) and isinstance(right, (int, float)):
                return left * int(right)
            self._check_numbers(left, right, op_token)
            return left * right
        if op_type == T.SLASH:
            self._check_numbers(left, right, op_token)
            if right == 0:
                raise LumenRuntimeError("Divisão por zero.", op_token)
            result = left / right
            return result
        if op_type == T.PERCENT:
            self._check_numbers(left, right, op_token)
            if right == 0:
                raise LumenRuntimeError("Módulo por zero.", op_token)
            return left % right
        if op_type == T.STAR_STAR:
            self._check_numbers(left, right, op_token)
            return left ** right
        if op_type == T.GT:
            self._check_comparable(left, right, op_token)
            return left > right
        if op_type == T.GTE:
            self._check_comparable(left, right, op_token)
            return left >= right
        if op_type == T.LT:
            self._check_comparable(left, right, op_token)
            return left < right
        if op_type == T.LTE:
            self._check_comparable(left, right, op_token)
            return left <= right
        if op_type == T.EQ:
            return self._is_equal(left, right)
        if op_type == T.NEQ:
            return not self._is_equal(left, right)
        raise LumenRuntimeError("Operador binário desconhecido.", op_token)

    def _eval_Call(self, expr):
        callee = self.evaluate(expr.callee)
        arguments = [self.evaluate(a) for a in expr.arguments]

        if not isinstance(callee, LumenCallable):
            raise LumenRuntimeError(f"'{type_name(callee)}' não é chamável.", expr.paren)

        arity = callee.arity()
        if arity != -1:
            if isinstance(callee, LumenFunction):
                max_args = len(callee.declaration.params)
                if len(arguments) < arity or len(arguments) > max_args:
                    raise LumenRuntimeError(
                        f"Esperado entre {arity} e {max_args} argumento(s), recebeu {len(arguments)}.",
                        expr.paren,
                    )
            elif len(arguments) != arity:
                raise LumenRuntimeError(
                    f"Esperado {arity} argumento(s), recebeu {len(arguments)}.", expr.paren
                )
        return callee.call(self, arguments)

    def _eval_FunctionExpr(self, expr):
        return LumenFunction(expr, self.environment)

    # ---------- utilitários ----------
    def is_truthy(self, value):
        if value is None or value is False:
            return False
        if value == 0 and isinstance(value, (int, float)) and not isinstance(value, bool):
            return False
        if value == "" or value == [] or value == {}:
            return False
        return True

    def _is_equal(self, a, b):
        if isinstance(a, bool) or isinstance(b, bool):
            return a is b
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return a == b
        return a == b if type(a) == type(b) else False

    def _check_number(self, value, token):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise LumenRuntimeError(f"Operando deve ser um número, recebeu '{type_name(value)}'.", token)

    def _check_numbers(self, a, b, token):
        self._check_number(a, token)
        self._check_number(b, token)

    def _check_comparable(self, a, b, token):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return
        if isinstance(a, str) and isinstance(b, str):
            return
        raise LumenRuntimeError(
            f"Não é possível comparar '{type_name(a)}' com '{type_name(b)}'.", token
        )
