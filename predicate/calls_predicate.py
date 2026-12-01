import ast
from collections.abc import Iterator
from typing import Any

from predicate.function_predicate import fn_p
from predicate.is_recursive_predicate import _function, _parse
from predicate.predicate import Predicate


def _called_names(fn: Any) -> set[str]:
    target = _function(fn)
    tree = _parse(target) if target else None
    if not tree:
        return set()
    nodes: Iterator[ast.AST]
    match tree.body[0]:
        case ast.FunctionDef(body=body) | ast.AsyncFunctionDef(body=body):  # not the decorators
            nodes = (node for statement in body for node in ast.walk(statement))
        case _:
            nodes = ast.walk(tree)
    return {
        name
        for node in nodes
        if isinstance(node, ast.Call)
        for name in [node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", None)]
        if name
    }


def calls_p(name: str) -> Predicate[Any]:
    """Heuristic: True for a function whose source calls ``name(...)`` or ``obj.name(...)``, otherwise False.

    Needs source: builtins, C extensions and the REPL never match. Purely syntactic, nothing is resolved.
    """
    return fn_p(lambda f: name in _called_names(f))
