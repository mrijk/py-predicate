from functools import lru_cache

from predicate import calls_p


def helper(x):
    return x


def by_name(x):
    return helper(x)


def by_attribute(items):
    items.append(1)


def nested(x):
    return [helper(i) for i in x]


@lru_cache(maxsize=1)
def decorated(x):
    return x


def test_calls_name():
    assert calls_p("helper")(by_name)
    assert calls_p("helper")(nested)
    assert not calls_p("other")(by_name)


def test_calls_attribute():
    assert calls_p("append")(by_attribute)


def test_not_decorator():
    assert not calls_p("lru_cache")(decorated)


def test_recursion_is_a_special_case():
    assert calls_p("by_name")(lambda: by_name(1))


def test_no_source():
    assert not calls_p("len")(len)
    assert not calls_p("len")(42)
