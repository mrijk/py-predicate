import ast
import inspect
import textwrap
from collections.abc import Callable
from typing import Any

from more_itertools import first


def get_fn_source(fn: Callable[..., Any]) -> dict[str, str]:
    """Return serializable info about fn's source."""
    try:
        source_file = inspect.getfile(fn)
    except (OSError, TypeError):
        return _builtin_info(fn)

    if fn.__name__ != "<lambda>":
        try:
            raw = inspect.getsource(fn)
            return {"source": textwrap.dedent(raw).strip()}
        except OSError:
            return _builtin_info(fn)

    return _get_lambda_source(source_file, fn)


def _get_lambda_source(source_file: str, fn: Callable[..., Any]) -> dict[str, str]:
    # Lambda: parse full file, find Lambda node on the right line
    try:
        with open(source_file) as f:
            tree = ast.parse(f.read())
    except (OSError, SyntaxError):
        return {}

    target_line = fn.__code__.co_firstlineno
    candidates = [n for n in ast.walk(tree) if isinstance(n, ast.Lambda) and n.lineno == target_line]

    match candidates:
        case []:
            return {}
        case [chosen]:
            pass
        case _:
            body_col = _get_body_col(fn)
            exact = [n for n in candidates if body_col is not None and n.body.col_offset == body_col]
            chosen = first(exact, default=first(candidates))

    return {"source": ast.unparse(chosen)}


def _builtin_info(fn: Callable[..., Any]) -> dict[str, str]:
    name = getattr(fn, "__qualname__", getattr(fn, "__name__", str(fn)))
    module = getattr(fn, "__module__", None)
    qualname = f"{module}.{name}" if module else name
    return {"qualname": qualname}


def _get_body_col(fn: Callable[..., Any]) -> int | None:
    try:
        cols = [col for _, _, col, _ in fn.__code__.co_positions() if col]
        return first(cols, default=None)
    except AttributeError:
        return None
