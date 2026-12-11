from typing import Any, NoReturn

import pytest

from predicate import is_str_p


def test_get_return_spec_uses_annotation():
    from predicate.result import unwrap
    from predicate.spec.spec_checking import get_return_spec

    def f() -> list[int]:
        return [1]

    def g() -> NoReturn:
        raise ValueError

    ret = unwrap(get_return_spec(f, {"args": {}}))["ret"]
    assert ret([1, 2]) is True
    assert ret(["a"]) is False

    assert unwrap(get_return_spec(g, {"args": {}}))["ret"](None) is False


def test_derived_spec_for_kwargs_is_a_constrained_annotation():
    from predicate import eq_p
    from predicate.result import unwrap
    from predicate.spec.exercise import exercise
    from predicate.spec.exercise.function import get_spec_from_function_annotation
    from predicate.spec.spec import InvalidSpecError
    from predicate.spec.spec_checking import check_signature_against_spec

    def f(x: int, **kwargs: Any) -> int:
        return x

    # the spec exercise derives itself (eq_p({}) for **kwargs) must pass the check it is given to again
    spec = unwrap(get_spec_from_function_annotation(f))
    assert len(list(exercise(f, spec, 5))) == 5

    # a spec that isn't a narrowing of the annotation is still rejected
    with pytest.raises(InvalidSpecError, match="not a constrained annotation"):
        unwrap(check_signature_against_spec(f, {"args": {"x": is_str_p}, "ret": eq_p(1)}))
