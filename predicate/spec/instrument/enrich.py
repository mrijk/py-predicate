"""Complete a spec with what the function's own annotations say."""

from collections.abc import Callable, Container, Iterator
from contextlib import suppress
from inspect import Parameter, Signature
from typing import Any

from more_itertools import first

from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result
from predicate.spec.annotation import get_return_predicate, param_predicate
from predicate.spec.hints import resolved_signature as resolve_signature
from predicate.spec.spec import InvalidSpecError, Spec, SpecResult
from predicate.spec.spec_checking import check_ret_name


def _check_snapshot(sig: Signature, spec: Spec) -> Result[None, InvalidSpecError]:
    snapshot = spec.get("snapshot", {})
    if unknown := first(snapshot.keys() - sig.parameters.keys(), False):
        return Error(InvalidSpecError(f"Snapshot parameter '{unknown}' not in function signature"))
    if snapshot and "old" in sig.parameters:
        return Error(InvalidSpecError("Parameter 'old' is reserved when snapshots are configured"))
    return Ok(None)


def _predicate_or_none(param: Parameter) -> Predicate[Any] | None:
    with suppress(Exception):  # not critical: a parameter without a predicate is left unchecked
        return param_predicate(param)
    return None


def _needs_predicate(param: Parameter, known: Container[str]) -> bool:
    return param.name not in known and param.annotation is not param.empty


def _annotated_predicates(sig: Signature, known: Container[str]) -> Iterator[tuple[str, Predicate[Any]]]:
    """Yield (name, predicate) for the annotated parameters that aren't in known."""
    candidates = (param for param in sig.parameters.values() if _needs_predicate(param, known))
    return ((param.name, predicate) for param in candidates if (predicate := _predicate_or_none(param)) is not None)


def _enriched(sig: Signature, spec: Spec) -> Spec:
    enriched: Spec = {**spec, "args": {**spec["args"], **dict(_annotated_predicates(sig, spec["args"]))}}

    if not enriched.get("ret") and sig.return_annotation is not sig.empty:
        enriched["ret"] = get_return_predicate(sig)

    return enriched


def check_spec(sig: Signature, spec: Spec) -> Result[None, InvalidSpecError]:
    """Check what is wrong with the spec whatever the annotations say: it only needs the parameter names."""
    return _check_snapshot(sig, spec).and_then(lambda _: check_ret_name(sig, spec))


def enrich_spec(func: Callable[..., Any], spec: Spec, sig: Signature | None = None) -> SpecResult:
    # unresolvable annotations become Any, with an UnresolvedAnnotationWarning
    sig = sig or resolve_signature(func)
    return check_spec(sig, spec).and_then(lambda _: Ok(_enriched(sig, spec)))
