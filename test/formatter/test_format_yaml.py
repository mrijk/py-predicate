from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    any_p,
    fn_p,
    ge_p,
    implies_p,
    is_falsy_p,
    is_instance_p,
    is_int_p,
    is_none_p,
    is_not_none_p,
    is_subclass_p,
    is_truthy_p,
    juxt_p,
    reduce_p,
    regex_p,
    tee_p,
    to_json,
)
from predicate.is_same_predicate import is_same_p
from predicate.named_predicate import NamedPredicate


def test_format_yaml_false(parsed):
    assert parsed(always_false_p) == to_json(always_false_p)


def test_format_yaml_true(parsed):
    assert parsed(always_true_p) == to_json(always_true_p)


def test_format_yaml_and(parsed):
    predicate = always_true_p & always_false_p

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_or(parsed):
    predicate = always_true_p | always_false_p

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_xor(parsed):
    predicate = always_true_p ^ always_false_p

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_not(parsed):
    predicate = ~always_true_p

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_all(parsed):
    predicate = all_p(predicate=always_true_p)

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_any(parsed):
    predicate = any_p(predicate=always_true_p)

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_is_instance_single(parsed):
    assert parsed(is_int_p) == to_json(is_int_p)


def test_format_yaml_is_instance_multiple(parsed):
    predicate = is_instance_p(int, str)

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_is_falsy(parsed):
    assert parsed(is_falsy_p) == to_json(is_falsy_p)


def test_format_yaml_is_truthy(parsed):
    assert parsed(is_truthy_p) == to_json(is_truthy_p)


def test_format_yaml_is_none(parsed):
    assert parsed(is_none_p) == to_json(is_none_p)


def test_format_yaml_is_not_none(parsed):
    assert parsed(is_not_none_p) == to_json(is_not_none_p)


def test_format_yaml_named(parsed):
    predicate = NamedPredicate(name="foo")

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_tee(parsed):
    predicate = tee_p(fn=lambda _: None)

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_fn(parsed):
    predicate = fn_p(lambda x: x)

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_juxt(parsed):
    predicate = juxt_p(always_true_p, always_false_p, evaluate=all_p(always_true_p))

    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_regex(parsed):
    assert parsed(regex_p(r"\d+")) == to_json(regex_p(r"\d+"))


def test_format_yaml_implies(parsed):
    assert parsed(implies_p(always_true_p)) == to_json(implies_p(always_true_p))


def test_format_yaml_is_subclass_single(parsed):
    assert parsed(is_subclass_p(int)) == to_json(is_subclass_p(int))


def test_format_yaml_is_subclass_union(parsed):
    assert parsed(is_subclass_p(int | str)) == to_json(is_subclass_p(int | str))


def test_format_yaml_is_same(parsed):
    assert parsed(is_same_p(always_true_p)) == to_json(is_same_p(always_true_p))


def test_format_yaml_reduce(parsed):
    predicate = reduce_p(lambda acc, x: (acc + x, ge_p(0)), 0)
    assert parsed(predicate) == to_json(predicate)


def test_format_yaml_unknown(unknown_p, parsed):
    assert parsed(unknown_p) == to_json(unknown_p)
