"""Objetos de runtime da linguagem Lumen: funções, classes, instâncias e módulos nativos."""

from .environment import Environment
from .errors import LumenRuntimeError, ReturnSignal


class LumenCallable:
    def arity(self):
        raise NotImplementedError

    def call(self, interpreter, arguments):
        raise NotImplementedError


class LumenFunction(LumenCallable):
    def __init__(self, declaration, closure, is_initializer=False):
        self.declaration = declaration  # FunctionExpr
        self.closure = closure
        self.is_initializer = is_initializer

    def bind(self, instance):
        env = Environment(self.closure)
        env.define("this", instance)
        return LumenFunction(self.declaration, env, self.is_initializer)

    def arity(self):
        required = len(self.declaration.params) - len(self.declaration.defaults)
        return required

    def call(self, interpreter, arguments):
        env = Environment(self.closure)
        params = self.declaration.params
        n_required = len(params) - len(self.declaration.defaults)
        if len(arguments) < n_required or len(arguments) > len(params):
            name = self.declaration.name or "<anônima>"
            raise LumenRuntimeError(
                f"Função '{name}' esperava entre {n_required} e {len(params)} argumento(s), "
                f"recebeu {len(arguments)}."
            )
        for i, p in enumerate(params):
            if i < len(arguments):
                env.define(p.lexeme, arguments[i])
            else:
                default_node = self.declaration.defaults[p.lexeme]
                env.define(p.lexeme, interpreter.evaluate(default_node))

        try:
            interpreter.execute_block(self.declaration.body, env)
        except ReturnSignal as r:
            if self.is_initializer:
                return self.closure.values.get("this")
            return r.value

        if self.is_initializer:
            return self.closure.values.get("this")
        return None

    def __str__(self):
        name = self.declaration.name or "anônima"
        return f"<função {name}>"


class NativeFunction(LumenCallable):
    """Envolve uma função Python nativa (built-in)."""

    def __init__(self, name, arity, fn):
        self.name = name
        self._arity = arity
        self.fn = fn

    def arity(self):
        return self._arity

    def call(self, interpreter, arguments):
        return self.fn(interpreter, arguments)

    def __str__(self):
        return f"<função nativa {self.name}>"


class LumenClass(LumenCallable):
    def __init__(self, name, superclass, methods):
        self.name = name
        self.superclass = superclass
        self.methods = methods  # dict nome -> LumenFunction

    def find_method(self, name):
        if name in self.methods:
            return self.methods[name]
        if self.superclass is not None:
            return self.superclass.find_method(name)
        return None

    def arity(self):
        initializer = self.find_method("init")
        return initializer.arity() if initializer else 0

    def call(self, interpreter, arguments):
        instance = LumenInstance(self)
        initializer = self.find_method("init")
        if initializer is not None:
            initializer.bind(instance).call(interpreter, arguments)
        return instance

    def __str__(self):
        return f"<classe {self.name}>"


class LumenInstance:
    def __init__(self, klass):
        self.klass = klass
        self.fields = {}

    def get(self, name_token):
        name = name_token.lexeme
        if name in self.fields:
            return self.fields[name]
        method = self.klass.find_method(name)
        if method is not None:
            return method.bind(self)
        raise LumenRuntimeError(f"Propriedade indefinida '{name}'.", name_token)

    def set(self, name_token, value):
        self.fields[name_token.lexeme] = value

    def __str__(self):
        return f"<instância de {self.klass.name}>"


class LumenModule:
    """Namespace simples para módulos nativos (math, string, etc.)."""

    def __init__(self, name, members):
        self.name = name
        self.members = members  # dict nome -> valor

    def get(self, name_token):
        name = name_token.lexeme
        if name in self.members:
            return self.members[name]
        raise LumenRuntimeError(f"O módulo '{self.name}' não possui '{name}'.", name_token)

    def __str__(self):
        return f"<módulo {self.name}>"
