from collections.abc import (
    Callable,
    Iterable,
)
from typing import TypeVar

import pytest

from predicate import (
    is_int_p,
)
from predicate.comp_predicate import comp_p
from predicate.predicate import Predicate
from predicate.result import unwrap
from predicate.spec.exercise import exercise
from predicate.spec.exercise.function import get_spec_from_function_annotation
from predicate.spec.spec import InvalidSpecError, Spec


def _compose[S, T](fn: Callable[[S], T], predicate: Predicate[T]) -> Predicate[S]:
    return comp_p(fn, predicate)


def _first_false[T](iterable: Iterable[T], predicate: Predicate[T]) -> T | None:
    return next((item for item in iterable if not predicate(item)), None)


def test_exercise_function_typevar_param_not_in_spec():
    T = TypeVar("T")

    def identity(x: T) -> int:
        return 0

    spec: Spec = {"args": {}, "ret": is_int_p}
    with pytest.raises(InvalidSpecError, match="not in spec"):
        list(exercise(identity, spec=spec))


def test_exercise_binds_a_type_var_shared_by_parameters():
    # without binding, the predicate may be one that can't evaluate the items of a mixed list
    for _ in range(20):
        assert len(list(exercise(_first_false, None, 10))) == 10


def test_exercise_binds_a_shared_type_var_to_one_type():
    seen = {type(item) for _run in range(20) for (items, _p), _r in exercise(_first_false, None, 10) for item in items}

    assert seen <= {int, str, float, bool}


def test_exercise_accepts_the_derived_spec_of_a_function_with_a_shared_type_var():
    # the sandbox derives the spec first and passes it back in, so the derived spec has to validate against the signature
    for _ in range(10):
        spec = unwrap(get_spec_from_function_annotation(_first_false))

        assert len(list(exercise(_first_false, spec, 5))) == 5


def test_exercise_derived_spec_with_a_shared_and_a_single_use_type_var():
    # T is shared by both parameters and gets bound, S is used once and stays free
    for _ in range(10):
        spec = unwrap(get_spec_from_function_annotation(_compose))

        assert len(list(exercise(_compose, spec, 3))) == 3
