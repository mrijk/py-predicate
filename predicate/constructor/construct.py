from collections.abc import Iterator, Sequence
from itertools import permutations
from typing import Annotated, Any

from more_itertools import first, take

from predicate import (
    always_false_p,
    always_true_p,
    ge_p,
    gt_p,
    is_bool_p,
    is_datetime_p,
    is_dict_p,
    is_falsy_p,
    is_float_p,
    is_int_p,
    is_list_p,
    is_none_p,
    is_not_none_p,
    is_set_p,
    is_str_p,
    is_truthy_p,
    le_p,
    lt_p,
    ne_p,
    zero_p,
)
from predicate.constructor.helpers import perfect_match, sort_by_match
from predicate.constructor.mutate import mutations
from predicate.has_length_predicate import has_length_p
from predicate.predicate import Predicate


def construct[T](false_set: Sequence[T], true_set: Sequence[T], attempts: int = 30) -> Predicate[T] | None:
    predicates = initial_predicates()

    while attempts > 0:
        sorted_by_match = sort_by_match(list(predicates), false_set=false_set, true_set=true_set)

        if perfect_match(matched := first(sorted_by_match), false_set=false_set, true_set=true_set):
            return matched

        predicates = create_mutations(take(20, sorted_by_match), false_set=false_set, true_set=true_set)

        attempts -= 1

    return None


def _compatible_klasses(left: Predicate[Any], right: Predicate[Any]) -> bool:
    def to_set(p: Predicate[Any]) -> set[type] | None:
        try:
            klass = p.klass
        except NotImplementedError:
            return None
        if klass in (Any, type(Any)):
            return None
        return set(klass) if isinstance(klass, tuple) else {klass}

    left_set = to_set(left)
    right_set = to_set(right)
    if left_set is None or right_set is None:
        return True
    return bool(left_set & right_set)


def create_mutations[T](
    candidates: Sequence[Predicate[Any]],
    false_set: Annotated[Sequence[T], has_length_p(ge_p(1))],  # a mutation picks one of its values
    true_set: Annotated[Sequence[T], has_length_p(ge_p(1))],
) -> Iterator[Predicate[Any]]:
    for candidate in candidates:
        yield from mutations(candidate, false_set=false_set, true_set=true_set)

    for left, right in permutations(candidates, 2):
        yield left | right
        if _compatible_klasses(left, right):
            yield left & right
            yield left ^ right


def initial_predicates() -> Iterator[Predicate[Any]]:
    yield always_false_p
    yield always_true_p
    yield ge_p(0)
    yield gt_p(0)
    yield is_bool_p
    yield is_datetime_p
    yield is_dict_p
    yield is_falsy_p
    yield is_float_p
    yield is_int_p
    yield is_list_p
    yield is_none_p
    yield is_not_none_p
    yield is_set_p
    yield is_str_p
    yield is_truthy_p
    yield le_p(0)
    yield lt_p(0)
    yield ne_p(0)
    yield zero_p
