from predicate import (
    count_p,
    eq_p,
    exactly_n,
    has_key_p,
    has_length_p,
    has_path_p,
    is_dict_of_p,
    is_frozendict_of_p,
    is_frozenset_of_p,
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


def test_format_json_has_key():
    predicate = has_key_p(eq_p("name"))

    json = to_json(predicate)

    assert json == {"has_key": {"key_p": {"eq": {"v": "name"}}}}


def test_format_json_keys_values():
    assert to_json(keys_p(eq_p("a"))) == {"keys": {"predicate": {"eq": {"v": "a"}}}}
    assert to_json(values_p(eq_p("a"))) == {"values": {"predicate": {"eq": {"v": "a"}}}}


def test_format_json_items():
    assert to_json(items_p(eq_p("a"))) == {"items": {"predicate": {"eq": {"v": "a"}}}}


def test_format_json_has_length():
    predicate = has_length_p(eq_p(3))

    json = to_json(predicate)

    assert json == {"has_length": {"length_p": {"eq": {"v": 3}}}}


def test_format_json_count():
    predicate = count_p(is_int_p, eq_p(2))

    json = to_json(predicate)

    assert json == {"count": {"predicate": {"is_instance": {"klass": ["int"]}}, "length_p": {"eq": {"v": 2}}}}


def test_format_json_list_of():
    predicate = is_list_of_p(is_int_p)

    json = to_json(predicate)

    assert json == {"list_of": {"predicate": {"is_instance": {"klass": ["int"]}}}}


def test_format_json_set_of():
    predicate = is_set_of_p(is_int_p)

    json = to_json(predicate)

    assert json == {"set_of": {"predicate": {"is_instance": {"klass": ["int"]}}}}


def test_format_json_frozendict_of():
    predicate = is_frozendict_of_p(("name", is_str_p))

    json = to_json(predicate)

    assert json == {"frozendict_of": {"kv": [[{"eq": {"v": "name"}}, {"is_instance": {"klass": ["str"]}}]]}}


def test_format_json_frozenset_of():
    predicate = is_frozenset_of_p(is_int_p)

    json = to_json(predicate)

    assert json == {"frozenset_of": {"predicate": {"is_instance": {"klass": ["int"]}}}}


def test_format_json_optional():
    predicate = optional(is_int_p)

    json = to_json(predicate)

    assert json == {"optional": {"predicate": {"is_instance": {"klass": ["int"]}}}}


def test_format_json_exactly():
    predicate = exactly_n(3, is_int_p)

    json = to_json(predicate)

    assert json == {"exactly": {"n": 3, "predicate": {"is_instance": {"klass": ["int"]}}}}


def test_format_json_tuple_of():
    predicate = is_tuple_of_p(is_int_p, is_str_p)

    json = to_json(predicate)

    assert json == {
        "tuple_of": {
            "predicates": [
                {"is_instance": {"klass": ["int"]}},
                {"is_instance": {"klass": ["str"]}},
            ]
        }
    }


def test_format_json_has_path():
    predicate = has_path_p(eq_p("a"), eq_p("b"))

    json = to_json(predicate)

    assert json == {"has_path": {"path": [{"eq": {"v": "a"}}, {"eq": {"v": "b"}}]}}


def test_format_json_match():
    predicate = match_p(is_int_p, is_str_p)

    json = to_json(predicate)

    assert json == {
        "match": {
            "predicates": [
                {"is_instance": {"klass": ["int"]}},
                {"is_instance": {"klass": ["str"]}},
            ],
            "full_match": False,
        }
    }


def test_format_json_dict_of():
    predicate = is_dict_of_p(("name", is_str_p))

    json = to_json(predicate)

    assert json == {"dict_of": {"kv": [[{"eq": {"v": "name"}}, {"is_instance": {"klass": ["str"]}}]]}}
