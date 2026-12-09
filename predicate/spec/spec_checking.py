"""Check a spec against a signature, and derive a spec from the annotations."""

from collections.abc import Callable, Iterator, Mapping
from functools import partial
from inspect import Parameter, Signature
from itertools import product
from typing import Any, TypeVar, get_origin

from more_itertools import first

from predicate.implies import implies
from predicate.is_predicate_of_p import IsPredicateOfPredicate
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, collect
from predicate.spec.annotation_predicates import (
    annotation_to_predicate,
    exercise_param_predicate,
    get_return_predicate,
    param_predicate,
)
from predicate.spec.signatures import resolved_signature
from predicate.spec.spec import InvalidSpecError, Spec, SpecResult
from predicate.spec.type_vars import (
    SHARED_TYPE_VAR_CHOICES,
    bind_shared_type_vars,
    is_free_type_var,
    substitute_type_vars,
    type_vars_of,
)


def ret_name(spec: Spec) -> str:
    return spec.get("ret_name", "ret")


def check_ret_name(sig: Signature, spec: Spec) -> Result[None, InvalidSpecError]:
    if "fn" in spec and (name := ret_name(spec)) in sig.parameters:
        msg = f"Parameter '{name}' clashes with the fn return value name, set 'ret_name' in the spec"
        return Error(InvalidSpecError(msg))
    return Ok(None)


def _check_parameters_in_signature(
    parameters: Mapping[str, Predicate[Any]], sig: Signature
) -> Result[Mapping[str, Predicate[Any]], InvalidSpecError]:
    if (key := first((key for key in parameters if key not in sig.parameters), None)) is not None:
        return Error(InvalidSpecError(f"Parameter '{key}' not in function signature"))
    return Ok(parameters)


def _validate_args(f: Callable[..., Any], spec: Spec) -> Result[Mapping[str, Predicate[Any]], InvalidSpecError]:
    # Copy, so filling in annotation predicates doesn't change the caller's spec
    parameters = dict(spec["args"])
    sig = resolved_signature(f)

    return check_ret_name(sig, spec).and_then(lambda _: _check_parameters_in_signature(parameters, sig))


def get_return_spec(f: Callable[..., Any], spec: Spec) -> SpecResult:
    if not spec.get("ret"):
        sig = resolved_signature(f)

        if sig.return_annotation == sig.empty:
            return Error(InvalidSpecError("Return annotation not in spec"))
        return Ok({**spec, "ret": annotation_to_predicate(sig.return_annotation)})
    return Ok(spec)


def check_signature_against_spec(f: Callable[..., Any], spec: Spec) -> SpecResult:
    sig = resolved_signature(f)
    check_parameters = partial(_check_parameters, sig)
    with_return_spec = partial(_with_return_spec, f, spec)

    return _validate_args(f, spec).and_then(check_parameters).and_then(with_return_spec)


def _with_return_spec(f: Callable[..., Any], spec: Spec, args: Mapping[str, Predicate[Any]]) -> SpecResult:
    return get_return_spec(f, spec).and_then(partial(_with_args, args))


def _with_args(args: Mapping[str, Predicate[Any]], spec: Spec) -> SpecResult:
    return Ok({**spec, "args": args})


def needs_spec_predicate(parameter: Parameter) -> bool:
    """Return True if the annotation doesn't constrain the parameter, so a spec has to name it."""
    annotation = parameter.annotation
    return annotation == parameter.empty or type(annotation) is TypeVar


def _bound_predicates(parameter: Parameter) -> Iterator[Predicate[Any]]:
    """Yield the predicate of the parameter for every way bind_shared_type_vars can bind its free TypeVars.

    A TypeVar the parameter shares with another one is bound, one it doesn't share stays free: None means unbound.
    """
    type_vars = [tv for tv in set(type_vars_of(parameter.annotation)) if is_free_type_var(tv)]
    for types_ in product((None, *SHARED_TYPE_VAR_CHOICES), repeat=len(type_vars)):
        bindings = {tv: t for tv, t in zip(type_vars, types_, strict=True) if t is not None}
        yield param_predicate(parameter.replace(annotation=substitute_type_vars(parameter.annotation, bindings)))


def _narrows_annotation(spec_p: Predicate[Any], parameter: Parameter) -> bool:
    if isinstance(spec_p, IsPredicateOfPredicate):  # the predicate for Predicate[X], see exercise_param_predicate
        return get_origin(parameter.annotation) is Predicate
    # implies() can't compare generic aliases such as Iterable[int] and Iterable[T], so also accept a bound annotation
    # Also accept what exercise derives itself: for **kwargs it is eq_p({}), which implies() can't compare to the annotation
    return (
        bool(implies(spec_p, param_predicate(parameter)))
        or spec_p in _bound_predicates(parameter)
        or spec_p == exercise_param_predicate(parameter)
    )


def _check_parameters(
    sig: Signature, parameters: Mapping[str, Predicate[Any]]
) -> Result[Mapping[str, Predicate[Any]], InvalidSpecError]:
    return collect({key: _check_parameter(key, parameter, parameters) for key, parameter in sig.parameters.items()})


def _check_parameter(
    key: str, parameter: Parameter, parameters: Mapping[str, Predicate[Any]]
) -> Result[Predicate[Any], InvalidSpecError]:
    """Return the predicate for the parameter: the one in the spec, or else the one derived from its annotation."""
    if key in parameters:
        if not needs_spec_predicate(parameter) and not _narrows_annotation(parameters[key], parameter):
            return Error(InvalidSpecError("Spec predicate is not a constrained annotation"))
        return Ok(parameters[key])
    if needs_spec_predicate(parameter):
        return Error(InvalidSpecError(f"Unannotated parameter '{key}' not in spec"))
    return Ok(exercise_param_predicate(parameter))


def is_unannotated_var_param(parameter: Parameter) -> bool:
    # Unannotated *args / **kwargs get no values: call_args then passes () and {}
    return parameter.annotation is parameter.empty and parameter.kind in (
        Parameter.VAR_POSITIONAL,
        Parameter.VAR_KEYWORD,
    )


def is_private_default_param(parameter: Parameter) -> bool:
    # `_re: Pattern = re.compile(...)`: an underscore plus a default means "don't pass this"; the default is used
    return parameter.name.startswith("_") and parameter.default is not parameter.empty


def is_skipped_param(parameter: Parameter) -> bool:
    """Parameters exercise generates no values for, so call_args leaves them out."""
    return is_unannotated_var_param(parameter) or is_private_default_param(parameter)


def no_spec_error(name: str, missing: str) -> InvalidSpecError:
    return InvalidSpecError(f"Cannot derive spec for '{name}': {missing}; pass a Spec or annotate it")


def _annotated_predicate(
    name: str, key: str, parameter: Parameter, make: Callable[[Parameter], Predicate[Any]]
) -> Result[Predicate[Any], InvalidSpecError]:
    if parameter.annotation == parameter.empty:
        return Error(no_spec_error(name, f"parameter '{key}' has no annotation"))
    return Ok(make(parameter))


def spec_from_signature(
    sig: Signature, name: str, param_predicate: Callable[[Parameter], Predicate[Any]]
) -> SpecResult:
    """Derive a spec from the annotations of sig; name is what an error calls the function or object."""
    if sig.return_annotation == sig.empty:
        return Error(no_spec_error(name, "missing return annotation"))

    parameters = bind_shared_type_vars({k: p for k, p in sig.parameters.items() if not is_skipped_param(p)})
    args = collect({k: _annotated_predicate(name, k, p, param_predicate) for k, p in parameters.items()})
    return args.and_then(lambda a: Ok({"args": a, "ret": get_return_predicate(sig)}))


def resolve_spec(f: Callable[..., Any], spec: Spec | None, derive: Callable[[], SpecResult]) -> SpecResult:
    """Return the spec checked against f's signature, or the one derived from its annotations if there is none."""
    return check_signature_against_spec(f, spec) if spec else derive()
