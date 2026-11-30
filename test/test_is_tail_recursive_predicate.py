from functools import cache

from predicate import is_tail_recursive_p


def factorial(n):
    return 1 if n <= 1 else n * factorial(n - 1)


def factorial_acc(n, acc=1):
    return acc if n <= 1 else factorial_acc(n - 1, acc * n)


def gcd(a, b):
    if b == 0:
        return a
    return gcd(b, a % b)


def gcd_in_else(a, b):
    if b == 0:
        return a
    return gcd_in_else(b, a % b)


def first_even(numbers):
    for n in numbers:
        if n % 2 == 0:
            return n
        return first_even(numbers[1:])
    return None


def collatz(n, steps=0):
    match n:
        case 1:
            return steps
        case _ if n % 2 == 0:
            return collatz(n // 2, steps + 1)
        case _:
            return collatz(3 * n + 1, steps + 1)


def and_or(n):
    return n == 0 or and_or(n - 1)


def not_last_operand(n):
    return not_last_operand(n - 1) or n == 0


def fibonacci(n):
    return n if n < 2 else fibonacci(n - 1) + fibonacci(n - 2)


def one_tail_one_not(n, acc=0):
    if n == 0:
        return acc
    if n % 2:
        return 1 + one_tail_one_not(n - 1, acc)
    return one_tail_one_not(n - 1, acc + 1)


def call_as_argument(n):
    return n if n == 0 else call_as_argument(call_as_argument(n - 1))


def statement_without_return(n):
    if n > 0:
        statement_without_return(n - 1)


def in_try(n):
    try:
        return 0 if n == 0 else in_try(n - 1)
    except ValueError:
        return -1


def in_with(n, lock):
    with lock:
        return 0 if n == 0 else in_with(n - 1, lock)


def in_comprehension(n):
    return [in_comprehension(k) for k in range(n)]


def in_nested_function(n):
    def inner():
        return in_nested_function(n - 1)

    return inner() if n else 0


def is_even(n):
    return True if n == 0 else is_odd(n - 1)


def is_odd(n):
    return False if n == 0 else is_even(n - 1)


def not_recursive(x):
    return x + 1


@cache
def cached_tail(n, acc=0):
    return acc if n == 0 else cached_tail(n - 1, acc + 1)


class Counter:
    def count_down(self, n):
        return 0 if n == 0 else self.count_down(n - 1)

    def count_up(self, n):
        return 0 if n == 0 else 1 + self.count_up(n - 1)

    @staticmethod
    def static_count_down(n):
        return 0 if n == 0 else Counter.static_count_down(n - 1)


tail_lambda = lambda n: 0 if n == 0 else tail_lambda(n - 1)  # noqa: E731
non_tail_lambda = lambda n: 0 if n == 0 else 1 + non_tail_lambda(n - 1)  # noqa: E731


def test_tail_recursive():
    assert is_tail_recursive_p(factorial_acc)


def test_plain_recursion_is_not_tail_recursive():
    assert not is_tail_recursive_p(factorial)
    assert not is_tail_recursive_p(fibonacci)


def test_return_in_if_and_else():
    assert is_tail_recursive_p(gcd)
    assert is_tail_recursive_p(gcd_in_else)


def test_return_in_loop():
    assert is_tail_recursive_p(first_even)


def test_return_in_match():
    assert is_tail_recursive_p(collatz)


def test_last_operand_of_a_boolean_expression():
    assert is_tail_recursive_p(and_or)
    assert not is_tail_recursive_p(not_last_operand)


def test_every_call_must_be_a_tail_call():
    assert not is_tail_recursive_p(one_tail_one_not)


def test_call_as_argument_is_not_a_tail_call():
    assert not is_tail_recursive_p(call_as_argument)


def test_call_without_return_is_not_a_tail_call():
    assert not is_tail_recursive_p(statement_without_return)


def test_call_in_try_or_with_is_not_a_tail_call():
    assert not is_tail_recursive_p(in_try)
    assert not is_tail_recursive_p(in_with)


def test_call_in_comprehension_or_nested_function_is_not_a_tail_call():
    assert not is_tail_recursive_p(in_comprehension)
    assert not is_tail_recursive_p(in_nested_function)


def test_mutual_recursion_is_excluded():
    assert not is_tail_recursive_p(is_even)
    assert not is_tail_recursive_p(is_odd)


def test_not_recursive():
    assert not is_tail_recursive_p(not_recursive)
    assert not is_tail_recursive_p(len)


def test_decorated_function():
    assert is_tail_recursive_p(cached_tail)


def test_methods():
    assert is_tail_recursive_p(Counter.count_down)
    assert is_tail_recursive_p(Counter.static_count_down)
    assert not is_tail_recursive_p(Counter.count_up)


def test_lambda():
    assert is_tail_recursive_p(tail_lambda)
    assert not is_tail_recursive_p(non_tail_lambda)
