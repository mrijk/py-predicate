from predicate import (
    count_p,
    eq_p,
    exactly_n,
    has_key_p,
    has_length_p,
    has_path_p,
    is_dict_of_p,
    is_int_p,
    is_list_of_p,
    is_set_of_p,
    is_str_p,
    is_tuple_of_p,
    items_p,
    keys_p,
    match_p,
    optional,
    to_json,
    values_p,
)


def test_format_yaml_keys_values(parsed):
    assert parsed(keys_p(eq_p("a"))) == to_json(keys_p(eq_p("a")))
    assert parsed(values_p(eq_p("a"))) == to_json(values_p(eq_p("a")))


def test_format_yaml_items(parsed):
    assert parsed(items_p(eq_p("a"))) == to_json(items_p(eq_p("a")))


def test_format_yaml_has_key(parsed):
    assert parsed(has_key_p(eq_p("name"))) == to_json(has_key_p(eq_p("name")))


def test_format_yaml_has_length(parsed):
    assert parsed(has_length_p(eq_p(3))) == to_json(has_length_p(eq_p(3)))


def test_format_yaml_count(parsed):
    assert parsed(count_p(is_int_p, eq_p(2))) == to_json(count_p(is_int_p, eq_p(2)))


def test_format_yaml_list_of(parsed):
    assert parsed(is_list_of_p(is_int_p)) == to_json(is_list_of_p(is_int_p))


def test_format_yaml_set_of(parsed):
    assert parsed(is_set_of_p(is_int_p)) == to_json(is_set_of_p(is_int_p))


def test_format_yaml_optional(parsed):
    assert parsed(optional(is_int_p)) == to_json(optional(is_int_p))


def test_format_yaml_exactly(parsed):
    assert parsed(exactly_n(3, is_int_p)) == to_json(exactly_n(3, is_int_p))


def test_format_yaml_tuple_of(parsed):
    assert parsed(is_tuple_of_p(is_int_p, is_str_p)) == to_json(is_tuple_of_p(is_int_p, is_str_p))


def test_format_yaml_has_path(parsed):
    assert parsed(has_path_p(eq_p("a"), eq_p("b"))) == to_json(has_path_p(eq_p("a"), eq_p("b")))


def test_format_yaml_match(parsed):
    assert parsed(match_p(is_int_p, is_str_p)) == to_json(match_p(is_int_p, is_str_p))


def test_format_yaml_dict_of(parsed):
    assert parsed(is_dict_of_p(("name", is_str_p))) == to_json(is_dict_of_p(("name", is_str_p)))
