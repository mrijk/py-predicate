from collections.abc import Iterable, Iterator
from typing import Any, TypeGuard, TypeVar

import pytest

from predicate import ge_p, is_bool_p, is_float_p, is_int_p, is_list_of_p, pos_p, zero_p
from predicate.predicate import Predicate
from predicate.spec.exercise import Spec, exercise
from predicate.spec.spec import InvalidSpecError, SpecViolationError


def test_exercise_zero_p():
    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p}

    result = list(exercise(zero_p, spec=spec))

    assert result


def test_exercise_pos_p():
    spec: Spec = {"args": {"x": is_int_p | is_float_p}, "ret": is_bool_p}

    result = list(exercise(pos_p, spec=spec))

    assert result


def test_exercise_class_with_generator_call():
    # #380: a callable object whose __call__ is a generator function is consumed too
    class Repeat:
        def __call__(self, n: int) -> Iterator[str]:
            yield from ["x"] * max(n, 0)

    assert all(result == ["x"] * max(args[0], 0) for args, result in exercise(Repeat(), n=5))


def test_exercise_class_with_call():
    class Foo:
        def __call__(self, x: int) -> bool:
            return True

    result = list(exercise(Foo()))

    assert result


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

    result = list(exercise(VarArgs()))
    assert result


def test_exercise_class_with_var_keyword():
    class VarKwargs:
        def __call__(self, **kwargs) -> int:  # unannotated **kwargs is skipped
            return 42

    result = list(exercise(VarKwargs()))
    assert result


# --- exercise_class: unannotated non-variadic param → InvalidSpecError ---


def test_exercise_class_unannotated_param():
    class BadSig:
        def __call__(self, x) -> int:
            return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'BadSig': parameter 'x' has no annotation"):
        list(exercise(BadSig()))


# --- exercise_class: Predicate used as callable (without spec) ---


def test_exercise_predicate_without_spec():
    result = list(exercise(zero_p))
    assert result


# --- exercise_class: no parameters ---


def test_exercise_class_no_params():
    class Answer:
        def __call__(self) -> int:
            return 42

    result = list(exercise(Answer()))
    assert result


# --- exercise_class: wrong return type ---


def test_exercise_class_wrong_return():
    class BadReturn:
        def __call__(self, x: int) -> int:
            return None  # type: ignore[return-value]

    with pytest.raises(SpecViolationError):
        list(exercise(BadReturn()))


# --- exercise_class: fn in spec ---


def test_exercise_class_with_fn_happy():
    class Doubler:
        def __call__(self, x: int) -> int:
            return x * 2

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn": lambda x, ret: ret == x * 2}

    result = list(exercise(Doubler(), spec=spec))
    assert result


def test_exercise_class_with_fn_fail():
    class Doubler:
        def __call__(self, x: int) -> int:
            return x * 3  # wrong

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn": lambda x, ret: ret == x * 2}

    with pytest.raises(SpecViolationError, match="^Not conform spec: fn constraint failed for inputs"):
        list(exercise(Doubler(), spec=spec))


# --- exercise_class: fn_p in spec ---


def test_exercise_class_with_fn_p_happy():
    class Doubler:
        def __call__(self, x: int) -> int:
            return x * 2

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn_p": lambda x: is_int_p}

    result = list(exercise(Doubler(), spec=spec))
    assert result


def test_exercise_class_with_fn_p_fail():
    class Doubler:
        def __call__(self, x: int) -> int:
            return -abs(x) - 1  # always less than x

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn_p": lambda x: ge_p(x)}

    with pytest.raises(SpecViolationError, match="^Not conform spec:"):
        list(exercise(Doubler(), spec=spec))


def test_exercise_predicate_klass_not_implemented():
    class MyPred(Predicate[Any]):
        def __call__(self, x: int) -> bool:
            return True

        # no get_klass() override → .klass raises NotImplementedError

    result = list(exercise(MyPred()))
    assert result


def test_exercise_class_typeguard_return():
    class MyCallable:
        def __call__(self, x: int) -> TypeGuard[int]:
            return x > 0

    result = list(exercise(MyCallable()))
    assert result


def test_exercise_class_typevar_param():
    T = TypeVar("T")

    class MyCallable:
        def __call__(self, x: T) -> bool:
            return True

    result = list(exercise(MyCallable()))
    assert result


@pytest.mark.asyncio
async def test_exercise_async_class_with_call():
    class AsyncAdder:
        async def __call__(self, x: int) -> int:
            return x + 1

    result = [r async for r in exercise(AsyncAdder())]
    assert result


@pytest.mark.asyncio
async def test_exercise_async_class_no_return_annotation():
    class AsyncNoReturn:
        async def __call__(self, x: int):
            return x

    with pytest.raises(InvalidSpecError, match="Cannot derive spec for 'AsyncNoReturn': missing return annotation"):
        async for _ in exercise(AsyncNoReturn()):
            pass


@pytest.mark.asyncio
async def test_exercise_async_class_with_spec():
    class AsyncAdder:
        async def __call__(self, x, y):
            return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}

    result = [r async for r in exercise(AsyncAdder(), spec=spec)]
    assert result


@pytest.mark.asyncio
async def test_exercise_async_class_no_params():
    class AsyncAnswer:
        async def __call__(self) -> int:
            return 42

    result = [r async for r in exercise(AsyncAnswer())]
    assert result


@pytest.mark.asyncio
async def test_exercise_async_class_wrong_return():
    class AsyncBadReturn:
        async def __call__(self, x: int) -> int:
            return None  # type: ignore[return-value]

    with pytest.raises(SpecViolationError):
        async for _ in exercise(AsyncBadReturn()):
            pass


@pytest.mark.asyncio
async def test_exercise_async_class_with_fn():
    class AsyncDoubler:
        async def __call__(self, x: int) -> int:
            return x * 2

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn": lambda x, ret: ret == x * 2}

    result = [r async for r in exercise(AsyncDoubler(), spec=spec)]
    assert result


@pytest.mark.asyncio
async def test_exercise_async_class_with_fn_fail():
    class AsyncDoubler:
        async def __call__(self, x: int) -> int:
            return x * 3  # wrong

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn": lambda x, ret: ret == x * 2}

    with pytest.raises(SpecViolationError, match="^Not conform spec: fn constraint failed for inputs"):
        async for _ in exercise(AsyncDoubler(), spec=spec):
            pass


@pytest.mark.asyncio
async def test_exercise_async_class_with_fn_p():
    class AsyncDoubler:
        async def __call__(self, x: int) -> int:
            return x * 2

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn_p": lambda x: is_int_p}

    result = [r async for r in exercise(AsyncDoubler(), spec=spec)]
    assert result


@pytest.mark.asyncio
async def test_exercise_async_class_with_fn_p_fail():
    class AsyncDoubler:
        async def __call__(self, x: int) -> int:
            return -abs(x) - 1

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_int_p, "fn_p": lambda x: ge_p(x)}

    with pytest.raises(SpecViolationError, match="^Not conform spec:"):
        async for _ in exercise(AsyncDoubler(), spec=spec):
            pass


def test_exercise_class_raises_expected():
    class Foo:
        def __call__(self, x: int) -> bool:
            raise ValueError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p, "raises": ValueError}

    result = list(exercise(Foo(), spec=spec))

    assert all(isinstance(r, ValueError) for _, r in result)


@pytest.mark.asyncio
async def test_exercise_async_class_raises_unexpected():
    class Foo:
        async def __call__(self, x: int) -> bool:
            raise KeyError

    spec: Spec = {"args": {"x": is_int_p}, "ret": is_bool_p, "raises": ValueError}

    with pytest.raises(SpecViolationError):
        [r async for r in exercise(Foo(), spec=spec)]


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
