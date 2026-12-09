import inspect
from collections.abc import Iterable
from typing import get_args

from predicate.predicate import Predicate
from predicate.spec.type_vars import bind_shared_type_vars


def test_bind_shared_type_vars_leaves_a_single_use_alone():
    def f[T](xs: list[T], y: int) -> T: ...

    parameters = dict(inspect.signature(f).parameters)

    assert bind_shared_type_vars(parameters) == parameters


def test_bind_shared_type_vars_replaces_a_shared_type_var():
    def f[T](xs: Iterable[T], p: Predicate[T]) -> T: ...

    bound = bind_shared_type_vars(dict(inspect.signature(f).parameters))

    (item_type,) = get_args(bound["xs"].annotation)
    assert item_type in (int, str, float)
    assert get_args(bound["p"].annotation) == (item_type,)
