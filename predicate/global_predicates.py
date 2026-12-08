from collections.abc import Callable
from dis import get_instructions
from types import CodeType
from typing import Any

from predicate.function_predicate import fn_p
from predicate.predicate import Predicate
from predicate.source_helpers import function

_GLOBAL_OPS = ("LOAD_GLOBAL", "STORE_GLOBAL", "DELETE_GLOBAL")


def _global_names(code: CodeType) -> set[str]:
    nested = (const for const in code.co_consts if isinstance(const, CodeType))
    return {i.argval for i in get_instructions(code) if i.opname in _GLOBAL_OPS}.union(*map(_global_names, nested))


def uses_global_p(name: str) -> Predicate[Callable[..., Any]]:
    """Heuristic: True for a function that reads or writes the global (or builtin) ``name``, otherwise False.

    Works on bytecode, so no source is needed, but builtins and C extensions never match.
    """
    return fn_p(lambda f: (target := function(f)) is not None and name in _global_names(target.__code__))


def _has_docstring(f: object) -> bool:
    return callable(f) and bool(f.__doc__ and f.__doc__.strip())


has_docstring_p: Predicate[object] = fn_p(_has_docstring)
"""Return True if the callable has a non-blank docstring, otherwise False."""
