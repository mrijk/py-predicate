"""Resolve the signature of a function or callable object, with its annotations evaluated."""

import contextlib
import sys
from collections.abc import Callable, Mapping
from contextlib import AbstractAsyncContextManager, AbstractContextManager
from inspect import Signature, isasyncgenfunction, isgeneratorfunction, isroutine, signature
from typing import Any

from predicate.spec.hints.evaluation import UNRESOLVABLE, hints_or_any, type_hints
from predicate.spec.hints.namespace import (
    imported_namespace,
    type_checking_namespace,
)


def forward_ref_signature(f: Callable[..., Any]) -> Signature:
    """Return the signature with its annotations as they are, unresolved ones as forward references (3.14+)."""
    if sys.version_info >= (3, 14):  # pragma: no cover
        from annotationlib import Format

        # On 3.14 annotations are evaluated lazily, so a name that only exists under TYPE_CHECKING raises here too
        return signature(f, annotation_format=Format.FORWARDREF)
    return signature(f)  # pragma: no cover


def is_context_manager_function(f: object) -> bool:
    # contextlib doesn't mark the function, but __wrapped__ is the (async) generator function it decorated. Other
    # decorators (singledispatch, functools.wraps) set __wrapped__ too, so also require the wrapper to come from contextlib
    wrapped = getattr(f, "__wrapped__", None)
    return (
        (isgeneratorfunction(wrapped) or isasyncgenfunction(wrapped))
        and not (isgeneratorfunction(f) or isasyncgenfunction(f))
        and getattr(getattr(f, "__code__", None), "co_filename", None) == contextlib.__file__
    )


def _imported_hints(owner: Callable[..., Any]) -> Mapping[str, Any]:
    # A quoted name inside an alias imported from another module, e.g. Union["DataTypeClass", ...] (#333)
    try:
        return type_hints(owner, imported_namespace(owner))
    except UNRESOLVABLE:
        return hints_or_any(owner, imported_namespace(owner))


def _resolved_hints(owner: Callable[..., Any]) -> Mapping[str, Any]:
    # Names the module only imports under `if TYPE_CHECKING:` are re-imported into localns
    try:
        return type_hints(owner, type_checking_namespace(owner))
    except NameError:
        return _imported_hints(owner)
    except (TypeError, AttributeError):
        # e.g. classmethod[Any, Any, Any]: only subscriptable for type checkers before 3.14
        return hints_or_any(owner, imported_namespace(owner))


def resolved_signature(f: Callable[..., Any], sig: Signature | None = None) -> Signature:
    """Return the signature of f with its annotations evaluated; sig is f's forward_ref_signature, if already read."""
    # get_type_hints also resolves nested string annotations, e.g. x: "str" under `from __future__ import annotations`
    sig = sig or forward_ref_signature(f)
    # Python < 3.14 get_type_hints rejects callable instances, so read the hints from their __call__
    owner = f if isroutine(f) else type(f).__call__
    hints = _resolved_hints(owner)
    parameters = [p.replace(annotation=hints.get(name, p.annotation)) for name, p in sig.parameters.items()]
    ret = hints.get("return", sig.return_annotation)
    if is_context_manager_function(f):
        # The annotation describes the undecorated generator; the decorated function returns a context manager (#326)
        is_async = isasyncgenfunction(getattr(f, "__wrapped__", None))
        ret = AbstractAsyncContextManager if is_async else AbstractContextManager
    return sig.replace(parameters=parameters, return_annotation=ret)
