import re

import pytest

from predicate import ge_p, is_int_p, is_str_p, pos_p
from predicate.list_of_predicate import is_list_of_p
from predicate.spec.exercise import exercise
from predicate.spec.spec import InvalidSpecError, Spec, SpecViolationError


def _max_of_two(x: int, y: int) -> int:
    return max(x, y)


async def _async_max_of_two(x: int, y: int) -> int:
    return max(x, y)


def _wrong_max_of_two(x: int, y: int) -> int:
    return x if x >= y else y - 1  # wrong


async def _async_wrong_max_of_two(x: int, y: int) -> int:
    return x if x >= y else y - 1  # wrong


_FN = {"fn": lambda x, y, ret: ret >= x and ret >= y}
_FN_P = {"fn_p": lambda x, y: ge_p(x) & ge_p(y)}


@pytest.mark.parametrize(
    "max_of_two", [pytest.param(_max_of_two, id="sync"), pytest.param(_async_max_of_two, id="async")]
)
@pytest.mark.parametrize("constraint", [pytest.param(_FN, id="fn"), pytest.param(_FN_P, id="fn_p")])
async def test_exercise_function_satisfies_constraint(max_of_two, constraint, collect_all):
    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, **constraint}

    calls = await collect_all(exercise(max_of_two, spec=spec, n=5))  # n=5: sampling, the first call gets 0 and 0

    assert calls
    assert all(result == max(x, y) for (x, y), result in calls)


@pytest.mark.parametrize(
    "wrong", [pytest.param(_wrong_max_of_two, id="sync"), pytest.param(_async_wrong_max_of_two, id="async")]
)
@pytest.mark.parametrize(
    "constraint, message",
    [
        pytest.param(_FN, "^Not conform spec: fn constraint failed for inputs", id="fn"),
        pytest.param(_FN_P, "^Not conform spec:", id="fn_p"),
    ],
)
async def test_exercise_function_violates_constraint(wrong, constraint, message, collect_all):
    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p, **constraint}

    with pytest.raises(SpecViolationError, match=message):
        await collect_all(exercise(wrong, spec=spec, n=100))


async def test_exercise_missing_return_annotation_in_spec(collect_all):
    def adder(x, y):
        return x + y

    spec: Spec = {  # type: ignore
        "args": {"x": is_int_p, "y": is_int_p},
    }

    with pytest.raises(InvalidSpecError, match="Return annotation not in spec"):
        await collect_all(exercise(adder, spec=spec))


async def test_exercise_no_types_defined(collect_all):
    def dup(x):
        return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'dup': missing return annotation"):
        await collect_all(exercise(dup))


async def test_exercise_generic_return_annotation(collect_all):
    def dup[T](x: T) -> T:
        return x

    [((x,), result)] = await collect_all(exercise(dup, n=1))

    assert result == x


async def test_exercise_unannotated_parameter_in_spec(collect_all):
    def adder(x, y):
        return x + y

    spec: Spec = {
        "args": {
            "x": is_int_p,
        },
        "ret": is_int_p,
    }

    with pytest.raises(InvalidSpecError, match="Unannotated parameter 'y' not in spec"):
        await collect_all(exercise(adder, spec=spec))


async def test_exercise_wrong_parameter_name(collect_all):
    def adder(x, y):
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "z": is_int_p}, "ret": is_int_p}

    with pytest.raises(InvalidSpecError, match="Parameter 'z' not in function signature"):
        await collect_all(exercise(adder, spec=spec))


async def test_exercise_wrong_return(collect_all):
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
        await collect_all(exercise(adder, spec=spec))


async def test_exercise_with_partial_spec(collect_all):
    def adder(x: int, y) -> int:
        return x + y

    spec: Spec = {
        "args": {
            "y": is_int_p,
        },
        "ret": is_int_p,
    }

    calls = await collect_all(exercise(adder, spec=spec, n=5))  # n=5: sampling, the first call gets 0 and 0

    assert calls
    assert all(result == x + y for (x, y), result in calls)


async def test_exercise_with_constrained_spec(collect_all):
    def adder(x: int, y: int) -> int:
        return x + y

    spec: Spec = {
        "args": {
            "x": pos_p,
            "y": is_int_p,
        },
        "ret": is_int_p,
    }

    calls = await collect_all(exercise(adder, spec=spec, n=5))

    assert calls
    assert all(x > 0 for (x, _), _ in calls)


async def test_exercise_with_constrained_spec_fail(collect_all):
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
        await collect_all(exercise(adder, spec=spec))


async def test_exercise_annotated_without_spec(collect_all):
    def adder(x: int, y: int) -> int:
        return x + y

    calls = await collect_all(exercise(adder, n=5))  # n=5: sampling, the first call gets 0 and 0

    assert calls
    assert all(result == x + y for (x, y), result in calls)


async def test_exercise_partially_annotate_without_spec(collect_all):
    def adder(x: int, y) -> int:
        return x + y

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'adder': parameter 'y' has no annotation"):
        await collect_all(exercise(adder))


async def test_exercise_infer_ret_from_annotation(collect_all):
    def adder(x, y) -> int:
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}}

    calls = await collect_all(exercise(adder, spec=spec, n=5))  # n=5: sampling, the first call gets 0 and 0

    assert calls
    assert all(result == x + y for (x, y), result in calls)


async def test_exercise_with_pre(collect_all):
    def span(lo, hi):
        return hi - lo

    spec: Spec = {"args": {"lo": is_int_p, "hi": is_int_p}, "ret": is_int_p, "pre": lambda lo, hi: lo <= hi}

    results = await collect_all(exercise(span, spec=spec, n=5))

    assert len(results) == 5
    assert all(ret >= 0 for _, ret in results)


async def test_exercise_with_unsatisfiable_pre(collect_all):
    def identity(x):
        return x

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "pre": lambda x: False}

    with pytest.raises(InvalidSpecError, match="Could not generate values satisfying pre after 1000 attempts"):
        await collect_all(exercise(identity, spec=spec))


async def test_exercise_with_fn_ret_name(collect_all):
    def r(x: int, ret: int) -> int:
        return x

    spec: Spec = {"args": {}, "fn": lambda x, ret, result: result == x, "ret_name": "result"}

    calls = await collect_all(exercise(r, spec=spec, n=5))  # n=5: sampling, the first call gets 0 and 0

    assert calls
    assert all(result == x for (x, _), result in calls)


async def test_exercise_with_fn_ret_name_clash(collect_all):
    def r(x: int, ret: int) -> int:
        return x

    spec: Spec = {"args": {}, "fn": lambda x, ret: True}

    with pytest.raises(InvalidSpecError, match="Parameter 'ret' clashes"):
        await collect_all(exercise(r, spec=spec, n=5))


async def test_exercise_passes_old_to_fn_with_snapshot(collect_all):
    def append(lst: list[int], x: int) -> None:
        lst.append(x)

    spec = {
        "args": {"lst": is_list_of_p(is_int_p), "x": is_int_p},
        "snapshot": {"lst": list.copy},
        "fn": lambda lst, x, ret, old: len(lst) == len(old["lst"]) + 1,
    }

    assert len(await collect_all(exercise(append, spec, 5))) == 5
