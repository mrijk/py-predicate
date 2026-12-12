"""Generate the arguments an exercised function is called with."""

from collections.abc import Callable, Iterable, Iterator
from inspect import Parameter, Signature
from itertools import islice, repeat, takewhile
from typing import Annotated, Any

from more_itertools import take

from predicate.always_true_predicate import always_true_p
from predicate.dict_of_predicate import is_dict_of_p
from predicate.ge_predicate import ge_p
from predicate.generator.generate_true import generate_true
from predicate.predicate import Predicate
from predicate.result import Error, Ok, Result, unwrap
from predicate.spec.spec import Arguments, InvalidSpecError, Spec

_positional_kinds = (Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD, Parameter.VAR_POSITIONAL)


def _positional_values(param: Parameter, arg: Any) -> Iterator[object]:
    yield from arg if param.kind == Parameter.VAR_POSITIONAL else [arg]


def _keyword_items(param: Parameter, arg: Any) -> Iterator[tuple[str, object]]:
    yield from arg.items() if param.kind == Parameter.VAR_KEYWORD else [(param.name, arg)]


def call_args(sig: Signature, value: Arguments) -> tuple[list[object], dict[str, object]]:
    # Leading parameters go positionally (in signature order) so *args and positional-only parameters bind correctly
    positional = list(
        takewhile(lambda param: param.name in value and param.kind in _positional_kinds, sig.parameters.values())
    )
    keyword = [param for param in list(sig.parameters.values())[len(positional) :] if param.name in value]
    args = [arg for param in positional for arg in _positional_values(param, value[param.name])]
    kwargs = dict(item for param in keyword for item in _keyword_items(param, value[param.name]))
    return args, kwargs


def _generate_with_pre_condition[T: Arguments](
    candidates: Iterable[T], *, pre: Callable[..., bool], n: int
) -> Result[list[T], InvalidSpecError]:
    max_attempts = 100 * n
    filtered_candidates = (value for value in islice(candidates, max_attempts) if pre(**value))
    values = take(n, filtered_candidates)
    if len(values) < n:
        return Error(InvalidSpecError(f"Could not generate values satisfying pre after {max_attempts} attempts"))
    return Ok(values)


def generate_values(spec: Spec, n: Annotated[int, ge_p(0)]) -> tuple[Predicate[Any], list[Arguments]]:
    parameters = spec["args"]
    return_p = spec.get("ret", always_true_p)  # ret is optional: without one any result will do
    if predicates := tuple(parameters.items()):
        candidates = generate_true(is_dict_of_p(*predicates))
        if pre := spec.get("pre"):
            values = unwrap(_generate_with_pre_condition(candidates, pre=pre, n=n))
        else:
            values = take(n, candidates)
    else:
        values = take(n, repeat({}))
    return return_p, values


def capture_old(spec: Spec, value: Arguments) -> Arguments:
    """Capture the spec's snapshots of the argument values, to be taken before the call (#238).

    An argument that isn't generated (e.g. a parameter left to its default) has nothing to snapshot.
    """
    return {name: capture(value[name]) for name, capture in spec.get("snapshot", {}).items() if name in value}
