from functools import wraps

from predicate import (
    is_async_generator_p,
    is_builtin_p,
    is_class_method_p,
    is_class_p,
    is_coroutine_function_p,
    is_decorated_p,
    is_generator_function_p,
    is_method_p,
    is_static_method_p,
)


class C:
    def m(self):
        pass

    @classmethod
    def cm(cls):
        pass

    @staticmethod
    def sm():
        pass


def gen():
    yield 1


async def agen():
    yield 1


async def coro():
    pass


def plain():
    pass


@wraps(plain)
def decorated():
    pass


def test_generators():
    assert is_generator_function_p(gen)
    assert not is_generator_function_p(plain)
    assert is_async_generator_p(agen)
    assert not is_async_generator_p(gen)


def test_coroutine():
    assert is_coroutine_function_p(coro)
    assert not is_coroutine_function_p(plain)


def test_methods():
    assert is_method_p(C().m)
    assert is_method_p(C.cm)
    assert not is_method_p(plain)
    assert is_class_method_p(C.cm)
    assert not is_class_method_p(C().m)
    assert is_static_method_p(C.__dict__["sm"])
    assert not is_static_method_p(plain)


def test_builtin_and_class():
    assert is_builtin_p(len)
    assert not is_builtin_p(plain)
    assert is_class_p(C)
    assert not is_class_p(C())


def test_decorated():
    assert is_decorated_p(decorated)
    assert not is_decorated_p(plain)
