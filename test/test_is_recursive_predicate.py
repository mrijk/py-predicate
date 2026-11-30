from functools import cache, partial, wraps

from predicate import is_recursive_p


def factorial(n):
    return 1 if n <= 1 else n * factorial(n - 1)


def add(x, y):
    return x + y


def is_even(n):
    return True if n == 0 else is_odd(n - 1)


def is_odd(n):
    return False if n == 0 else is_even(n - 1)


@cache
def fibonacci(n):
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


def logged(f):
    @wraps(f)
    def wrapper(*args):
        return f(*args)

    return wrapper


@logged
def countdown(n):
    return [] if n == 0 else [n, *countdown(n - 1)]


def recursion_through_a_lambda(n):
    return [recursion_through_a_lambda(x) for x in range(n)]


def shadowed(shadowed):
    return shadowed()


def calls_other_function_with_same_name(n):
    from math import factorial as factorial_of

    return factorial_of(n)


factorial_alias = factorial


class Tree:
    def count_down(self, n):
        return 0 if n == 0 else self.count_down(n - 1)

    def delegates_to_a_child(self, n):
        return self.children()[0].delegates_to_a_child(n)

    def children(self):
        return []

    def not_recursive(self):
        return self.children()

    @classmethod
    def build(cls, n):
        return cls() if n == 0 else cls.build(n - 1)

    @staticmethod
    def static_recursion(n):
        return n if n == 0 else Tree.static_recursion(n - 1)


def test_recursive_function():
    assert is_recursive_p(factorial)


def test_not_recursive_function():
    assert not is_recursive_p(add)


def test_mutual_recursion_is_excluded():
    assert not is_recursive_p(is_even)
    assert not is_recursive_p(is_odd)


def test_cached_function():
    assert is_recursive_p(fibonacci)


def test_decorated_function():
    assert is_recursive_p(countdown)


def test_recursion_inside_a_comprehension():
    assert is_recursive_p(recursion_through_a_lambda)


def test_alias_of_a_recursive_function():
    assert is_recursive_p(factorial_alias)


def test_nested_recursive_function():
    def inner(k):
        return 0 if k == 0 else inner(k - 1)

    assert is_recursive_p(inner)


def test_function_containing_a_recursive_function_is_not_recursive():
    def outer(n):
        def inner(k):
            return 0 if k == 0 else inner(k - 1)

        return inner(n)

    assert not is_recursive_p(outer)


def test_parameter_with_the_name_of_the_function():
    assert not is_recursive_p(shadowed)


def test_call_to_a_different_function_is_not_recursion():
    assert not is_recursive_p(calls_other_function_with_same_name)


def test_method_recursion_through_self():
    assert is_recursive_p(Tree.count_down)
    assert is_recursive_p(Tree().count_down)
    assert not is_recursive_p(Tree.not_recursive)


def test_call_on_another_object_is_not_found():
    # ponytail: only self, cls and resolvable names are followed
    assert not is_recursive_p(Tree.delegates_to_a_child)


def test_classmethod_recursion_through_cls():
    assert is_recursive_p(Tree.build)


def test_staticmethod_recursion():
    assert is_recursive_p(Tree.static_recursion)


def test_lambda_without_recursion():
    assert not is_recursive_p(lambda x: x + 1)


def test_no_function():
    assert not is_recursive_p(len)
    assert not is_recursive_p(partial(add, 1))
    assert not is_recursive_p(3)
