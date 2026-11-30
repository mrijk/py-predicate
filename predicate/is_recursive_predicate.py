import ast
from contextlib import suppress
from inspect import getsourcelines, isfunction, ismethod, unwrap
from textwrap import dedent
from types import FunctionType
from typing import Any, Final, Iterator

from predicate.function_predicate import fn_p
from predicate.predicate import Predicate


def _filled_cells(fn: FunctionType) -> Iterator[tuple[str, Any]]:
    for name, cell in zip(fn.__code__.co_freevars, fn.__closure__ or (), strict=True):
        with suppress(ValueError):  # an empty cell: a nested function that isn't assigned yet
            yield name, cell.cell_contents


def _scope(fn: FunctionType) -> dict[str, Any]:
    """Return the names a function resolves: its globals and the closure cells that are filled."""
    return fn.__globals__ | dict(_filled_cells(fn))


def _is_self_call(node: ast.AST, fn: Any, target: Any, scope: dict[str, Any]) -> bool:
    code = target.__code__
    match node:
        case ast.Call(func=ast.Name(id=name)):
            # A parameter or local with the name of the function is not the function
            return name not in code.co_varnames and any(scope.get(name) is candidate for candidate in (fn, target))
        case ast.Call(func=ast.Attribute(value=ast.Name(id=owner), attr=attr)):
            # A method calling itself through self or cls, or by way of its class (a staticmethod)
            # ponytail: only self, cls and a resolvable name; recursion on another object (child.depth()) is not found
            through_first_parameter = code.co_argcount > 0 and owner == code.co_varnames[0] and attr == target.__name__
            through_resolvable_owner = owner not in code.co_varnames and any(
                getattr(scope.get(owner), attr, None) is candidate for candidate in (fn, target)
            )
            return through_first_parameter or through_resolvable_owner
        case _:
            return False


def _is_recursive(fn: Any) -> bool:
    target = unwrap(fn)  # a decorated function: look at the function that was decorated
    target = target.__func__ if ismethod(target) else target
    if not isfunction(target):  # builtins, C extensions, partials, callable objects
        return False
    try:
        lines, _ = getsourcelines(target)
        tree = ast.parse(dedent("".join(lines)))
    except (OSError, TypeError, SyntaxError):  # no source: the REPL, or a lambda that isn't a whole statement
        return False
    scope = _scope(target)
    return any(_is_self_call(node, fn, target, scope) for node in ast.walk(tree))


is_recursive_p: Final[Predicate[Any]] = fn_p(fn=_is_recursive)
"""Heuristic: True for a function that calls itself, by name or, for a method, through its first parameter. Only direct
recursion counts: functions that call each other (mutual recursion) are not recursive."""
