from predicate import is_mutually_recursive_p


def is_even(n):
    return True if n == 0 else is_odd(n - 1)


def is_odd(n):
    return False if n == 0 else is_even(n - 1)


def a(n):
    return b(n)


def b(n):
    return c(n)


def c(n):
    return a(n) if n else 0


def factorial(n):
    return 1 if n <= 1 else n * factorial(n - 1)


def calls_even(n):
    return is_even(n)


def plain(n):
    return n


def test_mutual():
    assert is_mutually_recursive_p(is_even)
    assert is_mutually_recursive_p(is_odd)


def test_cycle_of_three():
    assert is_mutually_recursive_p(a)


def test_not_mutual():
    assert not is_mutually_recursive_p(factorial)
    assert not is_mutually_recursive_p(plain)
    assert not is_mutually_recursive_p(calls_even)  # reaches a cycle, but isn't on it
    assert not is_mutually_recursive_p(len)
