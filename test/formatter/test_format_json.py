import math

import pytest

from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    any_p,
    fn_p,
    implies_p,
    is_even_p,
    is_falsy_p,
    is_instance_p,
    is_int_p,
    is_none_p,
    is_not_none_p,
    is_odd_p,
    is_subclass_p,
    is_truthy_p,
    juxt_p,
    regex_p,
    tee_p,
    to_json,
)
from predicate.is_same_predicate import is_same_p
from predicate.named_predicate import NamedPredicate


def test_format_json_false():
    predicate = always_false_p

    json = to_json(predicate)

    assert json == {"false": False}


def test_format_json_true():
    predicate = always_true_p

    json = to_json(predicate)

    assert json == {"true": True}


def test_format_json_and():
    predicate = always_true_p & always_false_p

    json = to_json(predicate)

    assert json == {"and": {"left": {"true": True}, "right": {"false": False}}}


def test_format_json_or():
    predicate = always_true_p | always_false_p

    json = to_json(predicate)

    assert json == {"or": {"left": {"true": True}, "right": {"false": False}}}


def test_format_json_xor():
    predicate = always_true_p ^ always_false_p

    json = to_json(predicate)

    assert json == {
        "xor": {
            "left": {"true": True},
            "right": {"false": False},
        }
    }


def test_format_json_all():
    predicate = all_p(predicate=always_true_p)

    json = to_json(predicate)

    assert json == {"all": {"predicate": {"true": True}}}


def test_format_json_any():
    predicate = any_p(predicate=always_true_p)

    json = to_json(predicate)

    assert json == {"any": {"predicate": {"true": True}}}


def test_format_json_not():
    predicate = ~always_true_p

    json = to_json(predicate)

    assert json == {"not": {"predicate": {"true": True}}}


def test_format_json_fn():
    predicate = fn_p(lambda x: x)

    json = to_json(predicate)

    assert json == {"fn": {"name": "<lambda>", "source": "lambda x: x"}}


def test_format_json_fn_named_function():
    def is_positive(x: int) -> bool:
        return x > 0

    predicate = fn_p(is_positive)
    json = to_json(predicate)

    assert json["fn"]["name"] == "is_positive"
    assert "return x > 0" in json["fn"]["source"]


def test_format_json_fn_builtin():
    predicate = fn_p(math.isfinite)
    json = to_json(predicate)

    assert json["fn"]["name"] == "isfinite"
    assert json["fn"]["qualname"] == "math.isfinite"
    assert "source" not in json["fn"]


@pytest.mark.parametrize(
    ("predicate", "source"),
    [
        (is_even_p, "lambda x: x % 2 == 0"),
        (is_odd_p, "lambda x: x % 2 != 0"),
    ],
)
def test_format_json_fn_parity(predicate, source):
    json = to_json(predicate)

    assert json["fn"]["source"] == source


def test_format_json_is_falsy():
    predicate = is_falsy_p

    json = to_json(predicate)

    assert json == {"is_falsy": None}


def test_format_json_is_truthy():
    predicate = is_truthy_p

    json = to_json(predicate)

    assert json == {"is_truthy": None}


def test_format_json_named():
    predicate = NamedPredicate(name="foo")

    json = to_json(predicate)

    assert json == {"variable": "foo"}


def test_format_json_tee():
    predicate = tee_p(fn=lambda _: None)

    json = to_json(predicate)

    assert json == {"tee": None}


def test_format_json_juxt():
    predicate = juxt_p(always_true_p, always_false_p, evaluate=all_p(always_true_p))

    json = to_json(predicate)

    assert json == {
        "juxt": {
            "predicates": [{"true": True}, {"false": False}],
            "evaluate": {"all": {"predicate": {"true": True}}},
        }
    }


def test_format_json_is_instance_single():
    predicate = is_int_p

    json = to_json(predicate)

    assert json == {"is_instance": {"klass": ["int"]}}


def test_format_json_is_instance_multiple():
    predicate = is_instance_p(int, str)

    json = to_json(predicate)

    assert json == {"is_instance": {"klass": ["int", "str"]}}


def test_format_unknown(unknown_p):
    json = to_json(unknown_p)

    assert json == {"unknown": {}}


def test_format_json_is_none():
    json = to_json(is_none_p)

    assert json == {"is_none": None}


def test_format_json_is_not_none():
    json = to_json(is_not_none_p)

    assert json == {"is_not_none": None}


def test_format_json_regex():
    predicate = regex_p(r"\d+")

    json = to_json(predicate)

    assert json == {"regex": {"pattern": r"\d+"}}


def test_format_json_implies():
    predicate = implies_p(always_true_p)

    json = to_json(predicate)

    assert json == {"implies": {"predicate": {"true": True}}}


def test_format_json_is_subclass_single():
    predicate = is_subclass_p(int)

    json = to_json(predicate)

    assert json == {"is_subclass": {"klass": ["int"]}}


def test_format_json_is_subclass_union():
    predicate = is_subclass_p(int | str)

    json = to_json(predicate)

    assert json == {"is_subclass": {"klass": ["int", "str"]}}


def test_format_json_is_same():
    predicate = is_same_p(always_true_p)

    json = to_json(predicate)

    assert json == {"is_same": {"predicate": {"true": True}}}
