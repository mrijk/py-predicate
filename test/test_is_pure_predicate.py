import inspect
import os
import random
from datetime import datetime

import purity_helper as helper_module

from predicate import is_pure_p
from predicate.is_pure_predicate import find_impurity

counter = 0


def pure(x, y):
    return x + y


def uses_global(x):
    global counter
    counter += 1
    return x


def uses_print(x):
    print(x)  # noqa: T201
    return x


def uses_random(x):
    return x + random.random()  # noqa: S311


def uses_open(path):
    return open(path).read()


class Lazy:
    def __getattr__(self, name):
        raise RuntimeWarning("not configured")


lazy = Lazy()


def uses_lazy_attribute(x):
    return lazy.missing(x)


def uses_os(x):
    return os.getcwd() + x


def test_is_pure():
    assert is_pure_p(pure)
    assert is_pure_p(lambda x: x + 1)


def test_is_not_pure():
    assert not is_pure_p(uses_global)
    assert not is_pure_p(uses_print)
    assert not is_pure_p(uses_random)
    assert not is_pure_p(uses_open)
    assert not is_pure_p(uses_os)


def test_is_pure_nonlocal():
    def outer():
        n = 0

        def inner():
            nonlocal n
            n += 1

        return inner

    assert not is_pure_p(outer())


def test_is_pure_no_source():
    assert not is_pure_p(len)


def calls_impure(x):
    return uses_print(x)


def calls_calls_impure(x):
    return calls_impure(x)


def calls_pure(x):
    return pure(x, 1)


def calls_impure_via_module(x):
    return helper_module.impure_helper(x)


def recursive(n):
    return 1 if n == 0 else recursive(n - 1)


def mutual_a(n):
    return mutual_b(n)


def mutual_b(n):
    return mutual_a(n) if n else uses_print(n)


def calls_unknown(f, x):
    return f(x)


def test_transitive_impurity():
    assert not is_pure_p(calls_impure)
    assert not is_pure_p(calls_calls_impure)
    assert not is_pure_p(calls_impure_via_module)
    assert not is_pure_p(mutual_a)


def test_transitive_purity():
    assert is_pure_p(calls_pure)
    assert is_pure_p(recursive)
    assert is_pure_p(calls_unknown)  # unresolvable calls are not flagged


def test_transitive_via_closure():
    def inner(x):
        return uses_print(x)

    def outer(x):
        return inner(x)

    assert not is_pure_p(outer)


def line_of(fn, text):
    lines, start = inspect.getsourcelines(fn)
    return start + next(i for i, line in enumerate(lines) if text in line)


def test_find_impurity():
    here = "test_is_pure_predicate.py"
    assert find_impurity(pure) is None
    assert find_impurity(uses_global) == (
        "global-state",
        f"global statement ({here}:{line_of(uses_global, 'global counter')})",
    )
    assert find_impurity(uses_random) == (
        "randomness",
        f"calls random.random ({here}:{line_of(uses_random, 'random.random')})",
    )
    assert find_impurity(uses_os) == ("system", f"calls os.getcwd ({here}:{line_of(uses_os, 'os.getcwd')})")
    assert find_impurity(calls_impure) == (
        "io",
        f"calls uses_print ({here}:{line_of(calls_impure, 'return uses_print')}) -> calls print ({here}:{line_of(uses_print, '    print(')})",
    )
    assert find_impurity(len) == ("no-source", "no source available")


def uses_now():
    return datetime.now()


def builds_datetime():
    return datetime(2020, 1, 1)


def test_datetime():
    assert not is_pure_p(uses_now)
    assert find_impurity(uses_now).category == "time"
    assert is_pure_p(builds_datetime)


def appends(items):
    items.append(1)


def validates(x):
    if x < 0:
        raise ValueError("negative")


def stub(x): ...


def documented_stub(x):
    """Do nothing."""


def generates(x):
    yield x


def raises_in_nested_function_only(items):
    def inner():
        raise ValueError("never called")

    items.append(inner)


def builds_with_helper():
    items = []
    appends(items)
    return items


def test_function_without_result_has_side_effects():
    impurity = find_impurity(appends)

    assert impurity.category == "side-effect"
    assert "returns no result" in impurity.reason
    assert not is_pure_p(appends)


def test_function_that_raises_is_pure():
    assert is_pure_p(validates)


def test_stub_is_pure():
    assert is_pure_p(stub)
    assert is_pure_p(documented_stub)


def test_generator_is_pure():
    assert is_pure_p(generates)


def test_raise_in_nested_function_does_not_count():
    assert find_impurity(raises_in_nested_function_only).category == "side-effect"


def test_function_calling_one_without_result_is_pure():
    assert is_pure_p(builds_with_helper)


def test_attribute_access_that_raises_is_not_impure():
    assert is_pure_p(uses_lazy_attribute)
