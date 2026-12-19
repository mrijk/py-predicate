from collections.abc import Iterable, Iterator
from typing import Any, TypeGuard, TypeVar

import pytest

from predicate import eq_p, is_bool_p, is_float_p, is_int_p, is_list_of_p, pos_p, zero_p
from predicate.predicate import Predicate
from predicate.spec.exercise import exercise
from predicate.spec.spec import InvalidSpecError, Spec, SpecViolationError


@pytest.mark.parametrize(
    "spec",
    [
        pytest.param({"args": {"x": is_int_p}, "ret": is_bool_p}, id="explicit_spec"),
        pytest.param(None, id="derived_spec"),
    ],
)
async def test_exercise_zero_p(spec, collect_all):
    [((x,), result)] = await collect_all(exercise(zero_p, spec=spec, n=1))

    assert result == (x == 0)


async def test_exercise_pos_p(collect_all):
    spec: Spec = {"args": {"x": is_int_p | is_float_p}, "ret": is_bool_p}

    [((x,), result)] = await collect_all(exercise(pos_p, spec=spec, n=1))

    assert result == (x > 0)


async def test_exercise_class_with_generator_call(collect_all):
    # #380: a callable object whose __call__ is a generator function is consumed too
    class Repeat:
        def __call__(self, n: int) -> Iterator[str]:
            yield from ["x"] * max(n, 0)

    [((n,), result)] = await collect_all(exercise(Repeat(), n=1))

    assert result == ["x"] * max(n, 0)


async def test_exercise_class_with_call(collect_all):
    class Foo:
        def __call__(self, x: int) -> bool:
            return True

    [(_, result)] = await collect_all(exercise(Foo(), n=1))

    assert result is True


class _NoReturn:
    def __call__(self, x: int):
        return x


class _AsyncNoReturn:
    async def __call__(self, x: int):
        return x


@pytest.mark.parametrize("obj", [pytest.param(_NoReturn(), id="sync"), pytest.param(_AsyncNoReturn(), id="async")])
async def test_exercise_class_no_return_annotation(obj, collect_all):
    message = f"Cannot derive spec for '{type(obj).__name__}': missing return annotation"

    with pytest.raises(InvalidSpecError, match=message):
        await collect_all(exercise(obj))


class _VarArgs:
    def __call__(self, *args) -> int:  # unannotated *args is skipped
        return 42


class _VarKwargs:
    def __call__(self, **kwargs) -> int:  # unannotated **kwargs is skipped
        return 42


@pytest.mark.parametrize("obj", [pytest.param(_VarArgs(), id="args"), pytest.param(_VarKwargs(), id="kwargs")])
async def test_exercise_class_with_variadic_parameter(obj, collect_all):
    [(_, result)] = await collect_all(exercise(obj, n=1))

    assert result == 42


async def test_exercise_class_unannotated_param(collect_all):
    class BadSig:
        def __call__(self, x) -> int:
            return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'BadSig': parameter 'x' has no annotation"):
        await collect_all(exercise(BadSig()))


class _Answer:
    def __call__(self) -> int:
        return 42


class _AsyncAnswer:
    async def __call__(self) -> int:
        return 42


@pytest.mark.parametrize("obj", [pytest.param(_Answer(), id="sync"), pytest.param(_AsyncAnswer(), id="async")])
async def test_exercise_class_no_params(obj, collect_all):
    [(_, result)] = await collect_all(exercise(obj, n=1))

    assert result == 42


class _BadReturn:
    def __call__(self, x: int) -> int:
        return None  # type: ignore[return-value]


class _AsyncBadReturn:
    async def __call__(self, x: int) -> int:
        return None  # type: ignore[return-value]


@pytest.mark.parametrize("obj", [pytest.param(_BadReturn(), id="sync"), pytest.param(_AsyncBadReturn(), id="async")])
async def test_exercise_class_wrong_return(obj, collect_all):
    with pytest.raises(SpecViolationError, match="None is not an instance of type int"):
        await collect_all(exercise(obj))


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
async def test_exercise_class_satisfies_constraint(doubler, constraint, collect_all):
    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, **constraint}

    [((x,), result)] = await collect_all(exercise(doubler, spec=spec, n=1))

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
async def test_exercise_class_violates_constraint(wrong, constraint, message, collect_all):
    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, **constraint}

    with pytest.raises(SpecViolationError, match=message):
        await collect_all(exercise(wrong, spec=spec))


async def test_exercise_predicate_klass_not_implemented(collect_all):
    class MyPred(Predicate[Any]):
        def __call__(self, x: int) -> bool:
            return True

        # no get_klass() override → .klass raises NotImplementedError

    [(_, result)] = await collect_all(exercise(MyPred(), n=1))

    assert result is True


async def test_exercise_class_typeguard_return(collect_all):
    class MyCallable:
        def __call__(self, x: int) -> TypeGuard[int]:
            return x > 0

    [(_, result)] = await collect_all(exercise(MyCallable(), n=1))

    assert isinstance(result, bool)


async def test_exercise_class_typevar_param(collect_all):
    T = TypeVar("T")

    class MyCallable:
        def __call__(self, x: T) -> bool:
            return True

    [(_, result)] = await collect_all(exercise(MyCallable(), n=1))

    assert result is True


async def test_exercise_async_class_with_call(collect_all):
    class AsyncAdder:
        async def __call__(self, x: int) -> int:
            return x + 1

    [((x,), result)] = await collect_all(exercise(AsyncAdder(), n=1))

    assert result == x + 1


async def test_exercise_async_class_with_spec(collect_all):
    class AsyncAdder:
        async def __call__(self, x, y):
            return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}

    [((x, y), result)] = await collect_all(exercise(AsyncAdder(), spec=spec, n=1))

    assert result == x + y


async def test_exercise_class_raises_expected(collect_all):
    class Foo:
        def __call__(self, x: int) -> bool:
            raise ValueError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p, "raises": ValueError}

    [(_, error)] = await collect_all(exercise(Foo(), spec=spec, n=1))

    assert type(error) is ValueError


async def test_exercise_async_class_raises_unexpected(collect_all):
    class Foo:
        async def __call__(self, x: int) -> bool:
            raise KeyError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p, "raises": ValueError}

    with pytest.raises(SpecViolationError, match="unexpected exception KeyError"):
        await collect_all(exercise(Foo(), spec=spec))


async def test_exercise_class_passes_old_to_fn_with_snapshot(collect_all):
    class Append:
        def __call__(self, lst: list[int], x: int) -> None:
            lst.append(x)

    spec = {
        "args": {"lst": is_list_of_p(is_int_p), "x": is_int_p},
        "snapshot": {"lst": list.copy},
        "fn": lambda lst, x, ret, old: len(lst) == len(old["lst"]) + 1,
    }

    assert len(await collect_all(exercise(Append(), spec, 5))) == 5


@pytest.mark.parametrize("attempt", range(20))
async def test_exercise_class_binds_a_shared_type_var(attempt, collect_all):
    # #375: a TypeVar used by two parameters stands for one type per call, as it does for a function
    # Repeated because the type the TypeVar is bound to is chosen at random
    class FirstFalse:
        def __call__[S](self, items: Iterable[S], predicate: Predicate[S]) -> S | None:
            return next((item for item in items if not predicate(item)), None)

    assert len(await collect_all(exercise(FirstFalse(), n=5))) == 5
