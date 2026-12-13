"""Evaluate annotations at runtime; one that can't be evaluated becomes Any, with a warning (#292)."""

import inspect
import sys
import types
import warnings
from collections.abc import Callable, Iterator, Mapping
from typing import Any, ForwardRef, get_args, get_type_hints

from predicate.spec.hints.namespace import (
    imported_namespace_for_module,
    resolve_forward_ref,
    type_checking_namespace,
)
from predicate.spec.spec import UnresolvedAnnotationWarning

# What evaluating an annotation at runtime raises when a name only exists under TYPE_CHECKING, or isn't subscriptable
UNRESOLVABLE = (NameError, TypeError, AttributeError)


def _empty() -> None: ...


_empty_code = _empty.__code__

_unresolved_warning_registry: dict[str | tuple[str, type[Warning], int], int] = {}


def _forward_refs(hint: Any) -> Iterator[ForwardRef]:
    # Also nested ones, e.g. int | ForwardRef("Fraction") from an alias in another module
    if isinstance(hint, ForwardRef):
        yield hint
    for arg in get_args(hint):
        yield from _forward_refs(arg)


def type_hints(owner: Callable[..., Any], localns: Mapping[str, Any]) -> Mapping[str, Any]:
    if sys.version_info >= (3, 14):  # pragma: no cover
        from annotationlib import Format

        # include_extras keeps Annotated[T, ...]: its annotated-types constraints are checked too (#384)
        hints = get_type_hints(owner, localns=localns, format=Format.FORWARDREF, include_extras=True)
        # Names that are still unresolved raise NameError here; resolved_signature then falls back per annotation
        for ref in (ref for hint in hints.values() for ref in _forward_refs(hint)):
            ref.evaluate(locals=localns)
        return hints
    return get_type_hints(owner, localns=localns, include_extras=True)  # pragma: no cover


def _hint_or_any(owner: Callable[..., Any], name: str, raw: Any, localns: Mapping[str, Any]) -> Any:
    probe = types.FunctionType(_empty_code, dict(getattr(inspect.unwrap(owner), "__globals__", {})), name)
    probe.__annotations__ = {name: raw}  # a function with just this one annotation
    probe.__module__ = owner.__module__
    return _evaluate_or_any(lambda: type_hints(probe, localns)[name], owner, name)


def hints_or_any(owner: Callable[..., Any], localns: Mapping[str, Any]) -> Mapping[str, Any]:
    """Resolve each annotation on its own; one that can't be evaluated at runtime becomes Any, with a warning (#292)."""
    return {name: _hint_or_any(owner, name, raw, localns) for name, raw in _raw_annotations(owner).items()}


def _evaluate_or_any(evaluate: Callable[[], Any], owner: Callable[..., Any], name: str, kind: str = "") -> Any:
    """Return what evaluate gives; if the annotation can't be evaluated at runtime, warn and return Any (#292)."""
    try:
        return evaluate()
    except UNRESOLVABLE as e:
        _warn_unresolved(owner, name, e, kind)
        return Any


def _warn_unresolved(owner: Callable[..., Any], name: str, error: Exception, kind: str) -> None:
    message = (
        f"Annotation of {kind}{name!r} in {owner.__qualname__} can't be evaluated at runtime ({error}); treated as Any"
    )
    _warn(message, getattr(inspect.unwrap(owner), "__code__", None), owner.__module__)


def _warn(message: str, code: types.CodeType | None, module: str) -> None:
    # Attributed to the function's own source line; the registry makes the default filter show it once per message
    warnings.warn_explicit(
        message,
        UnresolvedAnnotationWarning,
        filename=code.co_filename if code else module,
        lineno=code.co_firstlineno if code else 0,
        module=module,
        registry=_unresolved_warning_registry,
    )


def _raw_annotations(owner: Callable[..., Any]) -> Mapping[str, Any]:
    if sys.version_info >= (3, 14):  # pragma: no cover
        from annotationlib import Format, get_annotations

        # Reading __annotations__ evaluates them on 3.14; FORWARDREF keeps unresolvable ones as ForwardRef
        return dict(get_annotations(owner, format=Format.FORWARDREF))
    return dict(getattr(owner, "__annotations__", {}))  # pragma: no cover


def resolve_or_any(ref: str | ForwardRef, module_name: str, owner: str) -> Any:
    try:
        return resolve_forward_ref(ref, module_name)
    except UNRESOLVABLE as e:
        # e.g. a TypeVar bound to a class that only exists under TYPE_CHECKING
        text = ref.__forward_arg__ if isinstance(ref, ForwardRef) else ref
        _warn(f"{text!r} in {owner} can't be evaluated at runtime ({e}); treated as Any", None, module_name)
        return Any


def class_hints(klass: type, include_extras: bool = False) -> Mapping[str, Any]:
    """Return the field annotations of a TypedDict or NamedTuple; ones that can't be evaluated become Any (#292)."""
    localns = type_checking_namespace(klass)
    try:
        return get_type_hints(klass, localns=localns, include_extras=include_extras)
    except UNRESOLVABLE:
        module = sys.modules.get(klass.__module__)
        globalns = {**imported_namespace_for_module(klass.__module__), **(vars(module) if module else {})}
        return {
            name: _class_hint(klass, name, raw, {**globalns, **localns}, include_extras)
            for name, raw in _raw_annotations(klass).items()
        }


def _class_hint(klass: type, name: str, raw: Any, namespace: dict[str, Any], include_extras: bool) -> Any:
    probe = types.SimpleNamespace(__annotations__={name: raw}, __module__=klass.__module__, __mro__=())
    return _evaluate_or_any(
        lambda: get_type_hints(probe, globalns=namespace, include_extras=include_extras)[name], klass, name, "field "
    )
