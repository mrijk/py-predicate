from collections.abc import Callable, Iterable

import pytest

from predicate.comp_predicate import comp_p
from predicate.predicate import Predicate
from predicate.result import unwrap
from predicate.spec.exercise import exercise
from predicate.spec.exercise.function import get_spec_from_function_annotation


def _first_false[T](iterable: Iterable[T], predicate: Predicate[T]) -> T | None:
    return next((item for item in iterable if not predicate(item)), None)


@pytest.mark.parametrize("attempt", range(20))
async def test_exercise_binds_a_type_var_shared_by_parameters(attempt, collect_all):
    # Repeated because the type the TypeVar is bound to is chosen at random.
    # Without binding, the predicate may be one that can't evaluate the items of a mixed list
    assert len(await collect_all(exercise(_first_false, None, 10))) == 10


async def test_exercise_shared_type_var_generates_only_simple_item_types(collect_all):
    calls = await collect_all(exercise(_first_false, None, 200))  # n=200: sampling, the bound type is random

    seen = {type(item) for (items, _predicate), _ in calls for item in items}

    assert seen
    assert seen <= {int, str, float, bool}


@pytest.mark.parametrize("attempt", range(10))
async def test_exercise_accepts_the_derived_spec_of_a_function_with_a_shared_type_var(attempt, collect_all):
    # Repeated because the bound type is random. The sandbox derives the spec first and passes it back in,
    # so the derived spec has to validate against the signature
    spec = unwrap(get_spec_from_function_annotation(_first_false))

    assert len(await collect_all(exercise(_first_false, spec, 5))) == 5


@pytest.mark.parametrize("attempt", range(10))
async def test_exercise_derived_spec_with_a_shared_and_a_single_use_type_var(attempt, collect_all):
    # Repeated because the bound type is random. T is shared by both parameters and gets bound, S is used once
    # and stays free
    def compose[S, T](fn: Callable[[S], T], predicate: Predicate[T]) -> Predicate[S]:
        return comp_p(fn, predicate)

    spec = unwrap(get_spec_from_function_annotation(compose))

    assert len(await collect_all(exercise(compose, spec, 3))) == 3
