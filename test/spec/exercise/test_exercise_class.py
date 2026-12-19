from collections.abc import Iterable, Iterator
from typing import Any, TypeGuard, TypeVar

import pytest

from predicate import eq_p, is_bool_p, is_float_p, is_int_p, is_list_of_p, pos_p, zero_p
from predicate.predicate import Predicate
from predicate.spec.exercise import exercise
from predicate.spec.spec import InvalidSpecError, Spec, SpecViolationError


async def _collect(items):
    # exercise gives an iterator for a sync callable and an async iterator for an async one
    if hasattr(items, "__aiter__"):
        return [item async for item in items]
    return list(items)


def test_exercise_zero_p():
    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p}

    [((x,), result)] = list(exercise(zero_p, spec=spec, n=1))

    assert result == (x == 0)


def test_exercise_pos_p():
    spec: Spec = {"args": {"x": is_int_p | is_float_p}, "ret": is_bool_p}

    [((x,), result)] = list(exercise(pos_p, spec=spec, n=1))

    assert result == (x > 0)


def test_exercise_class_with_generator_call():
    # #380: a callable object whose __call__ is a generator function is consumed too
    class Repeat:
        def __call__(self, n: int) -> Iterator[str]:
            yield from ["x"] * max(n, 0)

    [((n,), result)] = list(exercise(Repeat(), n=1))

    assert result == ["x"] * max(n, 0)


def test_exercise_class_with_call():
    class Foo:
        def __call__(self, x: int) -> bool:
            return True

    [(_, result)] = list(exercise(Foo(), n=1))

    assert result is True


# --- exercise_class: no return annotation → InvalidSpecError ---


def test_exercise_class_no_return_annotation():
    class NoReturn:
        def __call__(self, x: int):
            return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'NoReturn': missing return annotation"):
        list(exercise(NoReturn()))


# --- exercise_class: *args and **kwargs in __call__ are skipped ---


def test_exercise_class_with_var_positional():
    class VarArgs:
        def __call__(self, *args) -> int:  # unannotated *args is skipped
            return 42

    [(_, result)] = list(exercise(VarArgs(), n=1))

    assert result == 42


def test_exercise_class_with_var_keyword():
    class VarKwargs:
        def __call__(self, **kwargs) -> int:  # unannotated **kwargs is skipped
            return 42

    [(_, result)] = list(exercise(VarKwargs(), n=1))

    assert result == 42


# --- exercise_class: unannotated non-variadic param → InvalidSpecError ---


def test_exercise_class_unannotated_param():
    class BadSig:
        def __call__(self, x) -> int:
            return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'BadSig': parameter 'x' has no annotation"):
        list(exercise(BadSig()))


# --- exercise_class: Predicate used as callable (without spec) ---


def test_exercise_predicate_without_spec():
    [((x,), result)] = list(exercise(zero_p, n=1))

    assert result == (x == 0)


# --- exercise_class: no parameters ---


def test_exercise_class_no_params():
    class Answer:
        def __call__(self) -> int:
            return 42

    [(_, result)] = list(exercise(Answer(), n=1))

    assert result == 42


# --- exercise_class: wrong return type ---


def test_exercise_class_wrong_return():
    class BadReturn:
        def __call__(self, x: int) -> int:
            return None  # type: ignore[return-value]

    with pytest.raises(SpecViolationError, match="None is not an instance of type int"):
        list(exercise(BadReturn()))


# --- exercise_class: fn and fn_p in spec ---


class _Doubler:
    def __call__(self, x: int) -> int:
        return x * 2


class _AsyncDoubler:
    async def __call__(self, x: int) -> int:
        return x * 2


class _WrongDoubler:
    def __call__(self, x: int) -> int:
        return -abs(x) - 1  # wrong


class _AsyncWrongDoubler:
    async def __call__(self, x: int) -> int:
        return -abs(x) - 1  # wrong


_FN = {"fn": lambda x, ret: ret == x * 2}
_FN_P = {"fn_p": lambda x: eq_p(x * 2)}


@pytest.mark.parametrize("doubler", [pytest.param(_Doubler(), id="sync"), pytest.param(_AsyncDoubler(), id="async")])
@pytest.mark.parametrize("constraint", [pytest.param(_FN, id="fn"), pytest.param(_FN_P, id="fn_p")])
async def test_exercise_class_satisfies_constraint(doubler, constraint):
    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, **constraint}

    [((x,), result)] = await _collect(exercise(doubler, spec=spec, n=1))

    assert result == x * 2


@pytest.mark.parametrize(
    "wrong", [pytest.param(_WrongDoubler(), id="sync"), pytest.param(_AsyncWrongDoubler(), id="async")]
)
@pytest.mark.parametrize(
    "constraint, message",
    [
        pytest.param(_FN, "^Not conform spec: fn constraint failed for inputs", id="fn"),
        pytest.param(_FN_P, "^Not conform spec:", id="fn_p"),
    ],
)
async def test_exercise_class_violates_constraint(wrong, constraint, message):
    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, **constraint}

    with pytest.raises(SpecViolationError, match=message):
        await _collect(exercise(wrong, spec=spec))


def test_exercise_predicate_klass_not_implemented():
    class MyPred(Predicate[Any]):
        def __call__(self, x: int) -> bool:
            return True

        # no get_klass() override → .klass raises NotImplementedError

    [(_, result)] = list(exercise(MyPred(), n=1))

    assert result is True


def test_exercise_class_typeguard_return():
    class MyCallable:
        def __call__(self, x: int) -> TypeGuard[int]:
            return x > 0

    [((x,), result)] = list(exercise(MyCallable(), n=1))

    assert result == (x > 0)


def test_exercise_class_typevar_param():
    T = TypeVar("T")

    class MyCallable:
        def __call__(self, x: T) -> bool:
            return True

    [(_, result)] = list(exercise(MyCallable(), n=1))

    assert result is True


async def test_exercise_async_class_with_call():
    class AsyncAdder:
        async def __call__(self, x: int) -> int:
            return x + 1

    [((x,), result)] = await _collect(exercise(AsyncAdder(), n=1))

    assert result == x + 1


async def test_exercise_async_class_no_return_annotation():
    class AsyncNoReturn:
        async def __call__(self, x: int):
            return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'AsyncNoReturn': missing return annotation"):
        await _collect(exercise(AsyncNoReturn()))


async def test_exercise_async_class_with_spec():
    class AsyncAdder:
        async def __call__(self, x, y):
            return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}

    [((x, y), result)] = await _collect(exercise(AsyncAdder(), spec=spec, n=1))

    assert result == x + y


async def test_exercise_async_class_no_params():
    class AsyncAnswer:
        async def __call__(self) -> int:
            return 42

    [(_, result)] = await _collect(exercise(AsyncAnswer(), n=1))

    assert result == 42


async def test_exercise_async_class_wrong_return():
    class AsyncBadReturn:
        async def __call__(self, x: int) -> int:
            return None  # type: ignore[return-value]

    with pytest.raises(SpecViolationError, match="None is not an instance of type int"):
        await _collect(exercise(AsyncBadReturn()))


def test_exercise_class_raises_expected():
    class Foo:
        def __call__(self, x: int) -> bool:
            raise ValueError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p, "raises": ValueError}

    [(_, error)] = list(exercise(Foo(), spec=spec, n=1))

    assert type(error) is ValueError


async def test_exercise_async_class_raises_unexpected():
    class Foo:
        async def __call__(self, x: int) -> bool:
            raise KeyError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p, "raises": ValueError}

    with pytest.raises(SpecViolationError, match="unexpected exception KeyError"):
        await _collect(exercise(Foo(), spec=spec))


def test_exercise_class_passes_old_to_fn_with_snapshot():
    class Append:
        def __call__(self, lst: list[int], x: int) -> None:
            lst.append(x)

    spec = {
        "args": {"lst": is_list_of_p(is_int_p), "x": is_int_p},
        "snapshot": {"lst": list.copy},
        "fn": lambda lst, x, ret, old: len(lst) == len(old["lst"]) + 1,
    }

    assert len(list(exercise(Append(), spec, 5))) == 5


@pytest.mark.parametrize("attempt", range(20))
def test_exercise_class_binds_a_shared_type_var(attempt):
    # #375: a TypeVar used by two parameters stands for one type per call, as it does for a function
    class FirstFalse:
        def __call__[S](self, items: Iterable[S], predicate: Predicate[S]) -> S | None:
            return next((item for item in items if not predicate(item)), None)

    assert len(list(exercise(FirstFalse(), n=5))) == 5
