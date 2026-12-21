from predicate import is_int_p, is_odd_p
from predicate.spec.spec import Spec


def test_is_odd():
    assert not is_odd_p(0)
    assert is_odd_p(1)


def test_is_odd_exercise(exercised):
    spec: Spec = {
        "args": {"x": is_int_p},
    }
    assert len(exercised(is_odd_p, spec, 10)) == 10
