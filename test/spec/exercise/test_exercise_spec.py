import re

import pytest

from predicate import (
    ge_p,
    is_int_p,
    is_str_p,
    pos_p,
)
from predicate.list_of_predicate import is_list_of_p
from predicate.spec.exercise import exercise
from predicate.spec.spec import InvalidSpecError, Spec, SpecViolationError


def test_exercise_with_fn_happy():
    def max_int(x, y):
        return max(x, y)

    spec: Spec = {
        "args": {"x": is_int_p, "y": is_int_p},
        "ret": is_int_p,
        "fn": lambda x, y, ret: ret >= x and ret >= y,
    }

    result = list(exercise(max_int, spec=spec))
    assert result


def test_exercise_with_fn_fail():
    def max_int(x, y):
        return x if x >= y else y - 1

    spec: Spec = {
        "args": {"x": is_int_p, "y": is_int_p},
        "ret": is_int_p,
        "fn": lambda x, y, ret: ret >= x and ret >= y,
    }

    with pytest.raises(SpecViolationError, match="^Not conform spec: fn constraint failed for inputs"):
        list(exercise(max_int, spec=spec, n=100))


def test_exercise_with_fn_p_happy():
    def max_int(x, y):
        return max(x, y)

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, "fn_p": lambda x, y: ge_p(x) & ge_p(y)}

    result = list(exercise(max_int, spec=spec))
    assert result


def test_exercise_with_fn_p_fail():
    def max_int(x, y):
        return x if x >= y else y - 1

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, "fn_p": lambda x, y: ge_p(x) & ge_p(y)}

    with pytest.raises(SpecViolationError, match="^Not conform spec:"):
        list(exercise(max_int, spec=spec, n=100))


def test_exercise_missing_return_annotation_in_spec():
    def adder(x, y):
        return x + y

    spec: Spec = {  # type: ignore
        "args": {"x": is_int_p, "y": is_int_p},
    }

    with pytest.raises(InvalidSpecError, match="Return annotation not in spec"):
        list(exercise(adder, spec=spec))


def test_exercise_no_types_defined():
    def dup(x):
        return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'dup': missing return annotation"):
        list(exercise(dup))


def test_exercise_generic_return_annotation():
    def dup[T](x: T) -> T:
        return x

    result = list(exercise(dup))
    assert result


def test_exercise_unannotated_parameter_in_spec():
    def adder(x, y):
        return x + y

    spec: Spec = {
        "args": {
            "x": is_int_p,
        },
        "ret": is_int_p,
    }

    with pytest.raises(InvalidSpecError, match="Unannotated parameter 'y' not in spec"):
        list(exercise(adder, spec=spec))


def test_exercise_wrong_parameter_name():
    def adder(x, y):
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "z": is_int_p}, "ret": is_int_p}

    with pytest.raises(InvalidSpecError, match="Parameter 'z' not in function signature"):
        list(exercise(adder, spec=spec))


def test_exercise_wrong_return():
    def adder(x, y):
        return None  # Not an int!

    spec: Spec = {
        "args": {
            "x": is_int_p,
            "y": is_int_p,
        },
        "ret": is_int_p,
    }

    with pytest.raises(
        SpecViolationError,
        match=re.escape("Not conform spec: {'result': False, 'reason': 'None is not an instance of type int'}"),
    ):
        list(exercise(adder, spec=spec))


def test_exercise_with_partial_spec():
    def adder(x: int, y) -> int:
        return x + y

    spec: Spec = {
        "args": {
            "y": is_int_p,
        },
        "ret": is_int_p,
    }

    result = list(exercise(adder, spec=spec))
    assert result


def test_exercise_with_constrained_spec():
    def adder(x: int, y: int) -> int:
        return x + y

    spec: Spec = {
        "args": {
            "x": pos_p,
            "y": is_int_p,
        },
        "ret": is_int_p,
    }

    result = list(exercise(adder, spec=spec))
    assert result


def test_exercise_with_constrained_spec_fail():
    def adder(x: int, y: int) -> int:
        return x + y

    spec: Spec = {
        "args": {
            "x": is_int_p,
            "y": is_int_p | is_str_p,
        },
        "ret": is_int_p,
    }

    with pytest.raises(InvalidSpecError, match="Spec predicate is not a constrained annotation"):
        list(exercise(adder, spec=spec))


def test_exercise_annotated_without_spec():
    def adder(x: int, y: int) -> int:
        return x + y

    result = list(exercise(adder))
    assert result


def test_exercise_partially_annotate_without_spec():
    def adder(x: int, y) -> int:
        return x + y

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'adder': parameter 'y' has no annotation"):
        list(exercise(adder))


def test_exercise_infer_ret_from_annotation():
    def adder(x, y) -> int:
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}}

    result = list(exercise(adder, spec=spec))
    assert result


def test_exercise_with_pre():
    def span(lo, hi):
        assert lo <= hi
        return hi - lo

    spec: Spec = {"args": {"lo": is_int_p, "hi": is_int_p}, "ret": is_int_p, "pre": lambda lo, hi: lo <= hi}

    results = list(exercise(span, spec=spec))

    assert len(results) == 10
    assert all(ret >= 0 for _, ret in results)


def test_exercise_with_unsatisfiable_pre():
    def identity(x):
        return x

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "pre": lambda x: False}

    with pytest.raises(InvalidSpecError, match="Could not generate values satisfying pre after 1000 attempts"):
        list(exercise(identity, spec=spec))


def test_exercise_with_fn_ret_name():
    def r(x: int, ret: int) -> int:
        return x

    spec: Spec = {"args": {}, "fn": lambda x, ret, result: result == x, "ret_name": "result"}

    assert list(exercise(r, spec=spec, n=5))


def test_exercise_with_fn_ret_name_clash():
    def r(x: int, ret: int) -> int:
        return x

    spec: Spec = {"args": {}, "fn": lambda x, ret: True}

    with pytest.raises(InvalidSpecError, match="Parameter 'ret' clashes"):
        list(exercise(r, spec=spec, n=5))


def test_exercise_passes_old_to_fn_with_snapshot():
    def append(lst: list[int], x: int) -> None:
        lst.append(x)

    spec = {
        "args": {"lst": is_list_of_p(is_int_p), "x": is_int_p},
        "snapshot": {"lst": list.copy},
        "fn": lambda lst, x, ret, old: len(lst) == len(old["lst"]) + 1,
    }

    assert len(list(exercise(append, spec, 5))) == 5
