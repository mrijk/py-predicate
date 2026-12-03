from predicate import always_true_p, explain, in_p
from predicate.is_callable_predicate import is_callable_p


def test_is_callable():
    def correct(x: int) -> bool:
        return True

    def incorrect_param(x: float) -> bool:
        return True

    def incorrect_return(x: int) -> str:
        return "bar"

    predicate = is_callable_p([int], bool)

    assert not predicate(incorrect_return)
    assert not predicate(incorrect_param)
    assert predicate(correct)


def test_is_callable_explain_wrong_return_type():
    def incorrect_return(x: int) -> str:
        return "bar"

    predicate = is_callable_p([int], bool)

    expected = {"reason": "Wrong return type: <class 'str'>", "result": False}
    assert explain(predicate, incorrect_return) == expected


def test_is_callable_explain_wrong_parameter_types():
    def incorrect_return(x: str) -> bool:
        return True

    predicate = is_callable_p([int], bool)

    expected = {"reason": "Got type str, expected int", "result": False}
    assert explain(predicate, incorrect_return) == expected


def test_is_callable_explain_not_callable():
    predicate = is_callable_p([int], bool)

    expected = {"reason": "1 is not a Callable", "result": False}
    assert explain(predicate, 1) == expected


def test_is_callable_explain_wrong_number_of_parameters():
    def extra_param(x: int, y: int) -> bool:
        return True

    predicate = is_callable_p([int], bool)

    expected = {"reason": "Got 2 parameters, expected 1", "result": False}
    assert explain(predicate, extra_param) == expected


def test_is_callable_without_annotations():
    predicate = is_callable_p([], bool)

    assert not predicate(lambda: True)
    assert not predicate(len)
    assert not predicate.explain(len)["result"]


def test_is_callable_with_return_type_predicate():
    def returns_bool(x: int) -> bool:
        return True

    def returns_int(x: int) -> int:
        return 1

    def returns_str(x: int) -> str:
        return "bar"

    predicate = is_callable_p([int], in_p({bool, int}))

    assert predicate(returns_bool)
    assert predicate(returns_int)
    assert not predicate(returns_str)
    assert explain(predicate, returns_str) == {"reason": "Wrong return type: <class 'str'>", "result": False}


def test_is_callable_with_parameter_predicate():
    def takes_int(x: int) -> bool:
        return True

    def takes_str(x: str) -> bool:
        return True

    def takes_float(x: float) -> bool:
        return True

    predicate = is_callable_p([in_p({int, str})], bool)

    assert predicate(takes_int)
    assert predicate(takes_str)
    assert not predicate(takes_float)
    assert explain(predicate, takes_float)["reason"].startswith("Got type float, expected in_p(")


def test_is_callable_repr_with_predicate():
    assert repr(is_callable_p([in_p({int})], always_true_p)) == "is_callable_p([in_p(<class 'int'>)], always_true_p)"
