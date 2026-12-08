import ast
from collections.abc import Callable
from inspect import getsourcelines, isfunction, ismethod, unwrap
from textwrap import dedent
from types import FunctionType
from typing import Any


def function(fn: Callable[..., Any]) -> FunctionType | None:
    target = unwrap(fn)  # a decorated function: look at the function that was decorated
    target = target.__func__ if ismethod(target) else target
    return target if isfunction(target) else None  # not builtins, C extensions, partials, callable objects


def parse(target: FunctionType) -> ast.Module | None:
    try:
        lines, _ = getsourcelines(target)
        return ast.parse(dedent("".join(lines)))
    except (OSError, TypeError, SyntaxError):  # no source: the REPL, or a lambda that isn't a whole statement
        return None
