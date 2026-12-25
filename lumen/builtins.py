"""Funções nativas (built-ins) e módulos padrão da linguagem Lumen."""

import math
import time
import random as pyrandom

from .objects import NativeFunction, LumenModule
from .errors import LumenRuntimeError


def stringify(value):
    if value is None:
        return "nil"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, float):
        if value == int(value) and abs(value) != float("inf") and value == value:
            return str(int(value))
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_repr(v) for v in value) + "]"
    if isinstance(value, dict):
        items = ", ".join(f"{_repr(k)}: {_repr(v)}" for k, v in value.items())
        return "{" + items + "}"
    return str(value)


def _repr(value):
    if isinstance(value, str):
        return f'"{value}"'
    return stringify(value)


def type_name(value):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dict"
    from .objects import LumenFunction, NativeFunction as NF, LumenClass, LumenInstance
    if isinstance(value, (LumenFunction, NF)):
        return "function"
    if isinstance(value, LumenClass):
        return "class"
    if isinstance(value, LumenInstance):
        return value.klass.name
    return "object"


def make_globals(interpreter):
    from .environment import Environment
    env = Environment()

    def register(name, arity, fn):
        env.define(name, NativeFunction(name, arity, fn))

    # ---- IO ----
    def _print(interp, args):
        print(" ".join(stringify(a) for a in args))
        return None
    register("print", -1, _print)

    def _input(interp, args):
        prompt = stringify(args[0]) if args else ""
        try:
            return input(prompt)
        except EOFError:
            return None
    register("input", -1, _input)

    # ---- conversões ----
    def _str(interp, args):
        return stringify(args[0])
    register("str", 1, _str)

    def _num(interp, args):
        v = args[0]
        try:
            if isinstance(v, str):
                v = v.strip()
                return float(v) if ("." in v or "e" in v.lower()) else int(v)
            return v
        except ValueError:
            raise LumenRuntimeError(f"Não foi possível converter {v!r} para número.")
    register("num", 1, _num)

    def _int(interp, args):
        return int(args[0])
    register("int", 1, _int)

    def _bool(interp, args):
        return interpreter.is_truthy(args[0])
    register("bool", 1, _bool)

    def _type(interp, args):
        return type_name(args[0])
    register("type", 1, _type)

    # ---- coleções ----
    def _len(interp, args):
        v = args[0]
        if isinstance(v, (str, list, dict)):
            return len(v)
        raise LumenRuntimeError(f"'{type_name(v)}' não possui comprimento.")
    register("len", 1, _len)

    def _range(interp, args):
        nums = [int(a) for a in args]
        return list(range(*nums))
    register("range", -1, _range)

    def _push(interp, args):
        lst, val = args
        lst.append(val)
        return lst
    register("push", 2, _push)

    def _pop(interp, args):
        lst = args[0]
        if not lst:
            raise LumenRuntimeError("Não é possível remover de uma lista vazia.")
        return lst.pop()
    register("pop", 1, _pop)

    def _keys(interp, args):
        return list(args[0].keys())
    register("keys", 1, _keys)

    def _values(interp, args):
        return list(args[0].values())
    register("values", 1, _values)

    def _has_key(interp, args):
        d, k = args
        return k in d
    register("has_key", 2, _has_key)

    def _sorted_(interp, args):
        lst = list(args[0])
        reverse = bool(args[1]) if len(args) > 1 else False
        return sorted(lst, reverse=reverse)
    register("sorted", -1, _sorted_)

    def _reverse(interp, args):
        lst = list(args[0])
        lst.reverse()
        return lst
    register("reverse", 1, _reverse)

    def _map_(interp, args):
        lst, fn = args
        return [interp.call_function(fn, [x]) for x in lst]
    register("map", 2, _map_)

    def _filter_(interp, args):
        lst, fn = args
        return [x for x in lst if interp.is_truthy(interp.call_function(fn, [x]))]
    register("filter", 2, _filter_)

    def _reduce(interp, args):
        lst, fn = args[0], args[1]
        acc = args[2] if len(args) > 2 else None
        it = iter(lst)
        if acc is None:
            acc = next(it)
        for x in it:
            acc = interp.call_function(fn, [acc, x])
        return acc
    register("reduce", -1, _reduce)

    def _join(interp, args):
        lst = args[0]
        sep = args[1] if len(args) > 1 else ""
        return sep.join(stringify(x) for x in lst)
    register("join", -1, _join)

    def _split(interp, args):
        s, sep = args[0], args[1] if len(args) > 1 else None
        return s.split(sep) if sep is not None else s.split()
    register("split", -1, _split)

    def _upper(interp, args):
        return args[0].upper()
    register("upper", 1, _upper)

    def _lower(interp, args):
        return args[0].lower()
    register("lower", 1, _lower)

    def _trim(interp, args):
        return args[0].strip()
    register("trim", 1, _trim)

    def _replace(interp, args):
        s, old, new = args
        return s.replace(old, new)
    register("replace", 3, _replace)

    def _contains(interp, args):
        container, item = args
        return item in container
    register("contains", 2, _contains)

    def _min_(interp, args):
        vals = args[0] if len(args) == 1 and isinstance(args[0], list) else args
        return min(vals)
    register("min", -1, _min_)

    def _max_(interp, args):
        vals = args[0] if len(args) == 1 and isinstance(args[0], list) else args
        return max(vals)
    register("max", -1, _max_)

    def _sum_(interp, args):
        vals = args[0] if len(args) == 1 and isinstance(args[0], list) else args
        return sum(vals)
    register("sum", -1, _sum_)

    def _abs_(interp, args):
        return abs(args[0])
    register("abs", 1, _abs_)

    def _round_(interp, args):
        v = args[0]
        nd = int(args[1]) if len(args) > 1 else 0
        return round(v, nd) if nd else int(round(v))
    register("round", -1, _round_)

    def _clock(interp, args):
        return time.time()
    register("clock", 0, _clock)

    def _assert_(interp, args):
        cond = args[0]
        msg = stringify(args[1]) if len(args) > 1 else "Falha de asserção"
        if not interp.is_truthy(cond):
            raise LumenRuntimeError(msg)
        return None
    register("assert", -1, _assert_)

    # ---- módulo math ----
    math_module = LumenModule("math", {
        "pi": math.pi,
        "e": math.e,
        "sqrt": NativeFunction("sqrt", 1, lambda i, a: math.sqrt(a[0])),
        "pow": NativeFunction("pow", 2, lambda i, a: math.pow(a[0], a[1])),
        "floor": NativeFunction("floor", 1, lambda i, a: math.floor(a[0])),
        "ceil": NativeFunction("ceil", 1, lambda i, a: math.ceil(a[0])),
        "sin": NativeFunction("sin", 1, lambda i, a: math.sin(a[0])),
        "cos": NativeFunction("cos", 1, lambda i, a: math.cos(a[0])),
        "tan": NativeFunction("tan", 1, lambda i, a: math.tan(a[0])),
        "log": NativeFunction("log", -1, lambda i, a: math.log(*a)),
        "exp": NativeFunction("exp", 1, lambda i, a: math.exp(a[0])),
    })
    env.define("math", math_module)

    # ---- módulo random ----
    random_module = LumenModule("random", {
        "random": NativeFunction("random", 0, lambda i, a: pyrandom.random()),
        "randint": NativeFunction("randint", 2, lambda i, a: pyrandom.randint(int(a[0]), int(a[1]))),
        "choice": NativeFunction("choice", 1, lambda i, a: pyrandom.choice(a[0])),
        "shuffle": NativeFunction("shuffle", 1, lambda i, a: (pyrandom.shuffle(a[0]), a[0])[1]),
    })
    env.define("random", random_module)

    return env
