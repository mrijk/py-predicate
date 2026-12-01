from collections.abc import Callable
from inspect import Parameter, Signature, signature
from typing import Any, Final

from predicate.comp_predicate import comp_p
from predicate.eq_predicate import eq_p
from predicate.function_predicate import fn_p
from predicate.predicate import Predicate


def _params(f: Any) -> list[Parameter] | None:
    # None when there is no signature to inspect (some builtins, non-callables)
    try:
        return list(signature(f).parameters.values())
    except (TypeError, ValueError):
        return None


def _check(f: Any, test: Callable[[list[Parameter]], bool]) -> bool:
    params = _params(f)
    return params is not None and test(params)


def _has_signature(f: Any) -> bool:
    return _params(f) is not None


def arity_p(n: int | Predicate[int]) -> Predicate[Any]:
    """Return True if the number of parameters of the callable is n, or satisfies the predicate, otherwise False."""
    predicate = eq_p(n) if isinstance(n, int) else n
    return fn_p(_has_signature) & comp_p(lambda f: len(signature(f).parameters), predicate)


def has_param_p(name: str) -> Predicate[Any]:
    """Return True if the callable has a parameter with this name, otherwise False."""
    return fn_p(lambda f: _check(f, lambda ps: any(p.name == name for p in ps)))


is_variadic_p: Final[Predicate[Any]] = fn_p(
    lambda f: _check(f, lambda ps: any(p.kind in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD) for p in ps))
)
"""Return True if the callable has *args or **kwargs, otherwise False."""

is_keyword_only_p: Final[Predicate[Any]] = fn_p(
    lambda f: _check(f, lambda ps: any(p.kind is Parameter.KEYWORD_ONLY for p in ps))
)
"""Return True if the callable has keyword-only parameters, otherwise False."""

has_annotations_p: Final[Predicate[Any]] = fn_p(
    lambda f: (
        _params(f) is not None
        and (
            signature(f).return_annotation is not Signature.empty
            or any(p.annotation is not Parameter.empty for p in _params(f) or [])
        )
    )
)
"""Return True if the callable has a parameter or return annotation, otherwise False."""


def returns_type_p(tp: Any) -> Predicate[Any]:
    """Return True if the return annotation of the callable is tp, otherwise False."""
    return fn_p(lambda f: _params(f) is not None and signature(f).return_annotation == tp)
