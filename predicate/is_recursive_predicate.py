import ast
from collections.abc import Iterator
from contextlib import suppress
from inspect import getsourcelines, isfunction, ismethod, unwrap
from textwrap import dedent
from types import FunctionType
from typing import Any, Final

from predicate.function_predicate import fn_p
from predicate.predicate import Predicate


def _filled_cells(fn: FunctionType) -> Iterator[tuple[str, Any]]:
    for name, cell in zip(fn.__code__.co_freevars, fn.__closure__ or (), strict=True):
        with suppress(ValueError):  # an empty cell: a nested function that isn't assigned yet
            yield name, cell.cell_contents


def _scope(fn: FunctionType) -> dict[str, Any]:
    """Return the names a function resolves: its globals and the closure cells that are filled."""
    return fn.__globals__ | dict(_filled_cells(fn))


def _is_self_call(call: ast.Call, fn: Any, target: Any, scope: dict[str, Any]) -> bool:
    code = target.__code__
    match call.func:
        case ast.Name(id=name):
            # A parameter or local with the name of the function is not the function
            return name not in code.co_varnames and any(scope.get(name) is candidate for candidate in (fn, target))
        case ast.Attribute(value=ast.Name(id=owner), attr=attr):
            # A method calling itself through self or cls, or by way of its class (a staticmethod)
            # ponytail: only self, cls and a resolvable name; recursion on another object (child.depth()) is not found
            through_first_parameter = code.co_argcount > 0 and owner == code.co_varnames[0] and attr == target.__name__
            through_resolvable_owner = owner not in code.co_varnames and any(
                getattr(scope.get(owner), attr, None) is candidate for candidate in (fn, target)
            )
            return through_first_parameter or through_resolvable_owner
        case _:
            return False


_NO_SOURCE: Final[tuple[ast.Module, list[ast.Call]]] = (ast.Module(body=[], type_ignores=[]), [])


def _self_calls(fn: Any) -> tuple[ast.Module, list[ast.Call]]:
    """Return the parsed source of fn and the calls in it to fn itself."""
    target = unwrap(fn)  # a decorated function: look at the function that was decorated
    target = target.__func__ if ismethod(target) else target
    if not isfunction(target):  # builtins, C extensions, partials, callable objects
        return _NO_SOURCE
    try:
        lines, _ = getsourcelines(target)
        tree = ast.parse(dedent("".join(lines)))
    except (OSError, TypeError, SyntaxError):  # no source: the REPL, or a lambda that isn't a whole statement
        return _NO_SOURCE
    scope = _scope(target)
    return tree, [
        node for node in ast.walk(tree) if isinstance(node, ast.Call) and _is_self_call(node, fn, target, scope)
    ]


def _tail_expressions(expr: ast.expr) -> Iterator[ast.expr]:
    """Yield the expressions whose value is the value of expr."""
    match expr:
        case ast.IfExp(body=body, orelse=orelse):
            yield from _tail_expressions(body)
            yield from _tail_expressions(orelse)
        case ast.BoolOp(values=values):  # only the last operand: the others are tested
            yield from _tail_expressions(values[-1])
        case _:
            yield expr


def _tail_returns(body: list[ast.stmt]) -> Iterator[ast.Return]:
    """Yield the return statements that leave the function directly.

    Not those in a try or with (the call is guarded or followed by a cleanup) or in a nested function or class.
    """
    for statement in body:
        match statement:
            case ast.Return():
                yield statement
            case ast.If() | ast.For() | ast.AsyncFor() | ast.While():
                yield from _tail_returns(statement.body)
                yield from _tail_returns(statement.orelse)
            case ast.Match(cases=cases):
                yield from (ret for case in cases for ret in _tail_returns(case.body))


def _tail_calls(tree: ast.Module) -> set[ast.expr]:
    """Return the calls in the function (or lambda) in tree whose result is returned as is."""
    match tree.body[0]:
        case ast.FunctionDef(body=body) | ast.AsyncFunctionDef(body=body):
            tail = [ret.value for ret in _tail_returns(body) if ret.value is not None]
        case ast.Assign(value=ast.Lambda(body=value)):  # f = lambda ...
            tail = [value]
        case _:
            tail = []
    return {call for value in tail for call in _tail_expressions(value) if isinstance(call, ast.Call)}


def _is_recursive(fn: Any) -> bool:
    return bool(_self_calls(fn)[1])


def _is_tail_recursive(fn: Any) -> bool:
    tree, calls = _self_calls(fn)
    return bool(calls) and set(calls) <= _tail_calls(tree)


is_recursive_p: Final[Predicate[Any]] = fn_p(fn=_is_recursive)
"""Heuristic: True for a function that calls itself, by name or, for a method, through its first parameter. Only direct
recursion counts: functions that call each other (mutual recursion) are not recursive."""

is_tail_recursive_p: Final[Predicate[Any]] = fn_p(fn=_is_tail_recursive)
"""Heuristic: True for a recursive function whose every call to itself is a tail call: its result is returned as is, as
in ``return f(n - 1, acc * n)``, also from the branches of a conditional expression and the last operand of ``and`` and
``or``. Not a call that is part of a larger expression, in a try or with, in a comprehension, lambda or nested function,
or that is awaited or yielded from."""
