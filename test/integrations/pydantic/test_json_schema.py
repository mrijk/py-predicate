from typing import Annotated

import pytest
from pydantic import BaseModel, TypeAdapter

from predicate import (
    all_p,
    always_false_p,
    always_true_p,
    any_p,
    eq_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    gt_le_p,
    gt_lt_p,
    gt_p,
    has_length_p,
    in_p,
    is_dict_of_p,
    is_even_p,
    is_instance_p,
    is_int_p,
    is_list_of_p,
    is_none_p,
    is_not_none_p,
    is_str_p,
    is_tuple_of_p,
    le_p,
    lt_p,
    ne_p,
    regex_p,
)
from predicate.integrations.pydantic import PredicateValidator, predicate_to_json_schema


@pytest.mark.parametrize(
    "predicate, expected",
    [
        (ge_p(1), {"minimum": 1}),
        (gt_p(1), {"exclusiveMinimum": 1}),
        (le_p(1), {"maximum": 1}),
        (lt_p(1), {"exclusiveMaximum": 1}),
        (eq_p(3), {"const": 3}),
        (in_p({1}), {"enum": [1]}),
        (ge_p(0) & lt_p(100), {"minimum": 0, "exclusiveMaximum": 100}),
        (ge_p(0) & ge_p(5), {"allOf": [{"minimum": 0}, {"minimum": 5}]}),
        (ge_p(0) & ge_p(0), {"minimum": 0}),
        (lt_p(0) | gt_p(10), {"anyOf": [{"exclusiveMaximum": 0}, {"exclusiveMinimum": 10}]}),
        (~eq_p(3), {"not": {"const": 3}}),
        (regex_p("a|b"), {"pattern": "^(?:a|b)"}),
        (regex_p("(?u)a|b"), {}),
        (regex_p("a(?i:b)"), {}),
        (regex_p("(?:a|b)"), {"pattern": "^(?:(?:a|b))"}),
        (regex_p("(?i)a|b"), {}),
        (regex_p("(?sm)a|b"), {}),
        (ge_p(1) & regex_p("(?i)a"), {"minimum": 1}),
        (all_p(ge_p(0)), {"items": {"minimum": 0}}),
        (any_p(ge_p(0)), {"contains": {"minimum": 0}}),
        (ge_le_p(1, 5), {"minimum": 1, "maximum": 5}),
        (ge_lt_p(1, 5), {"minimum": 1, "exclusiveMaximum": 5}),
        (gt_le_p(1, 5), {"exclusiveMinimum": 1, "maximum": 5}),
        (gt_lt_p(1, 5), {"exclusiveMinimum": 1, "exclusiveMaximum": 5}),
        (ge_le_p("a", "z"), {}),
        (ge_p("a"), {}),
        (ge_p(True), {}),
        (in_p(frozenset({"b", "c", "a"})), {"enum": ["a", "b", "c"]}),
        (ne_p(3), {"not": {"const": 3}}),
        (ne_p(object()), {}),
        (is_none_p, {"type": "null"}),
        (is_not_none_p, {"not": {"type": "null"}}),
        (always_true_p, {}),
        (always_false_p, {"not": {}}),
        (ge_p(0) ^ le_p(5), {"oneOf": [{"minimum": 0}, {"maximum": 5}]}),
        (ge_p(0) ^ is_even_p, {}),
        (is_str_p, {"type": "string"}),
        (is_int_p, {"type": "integer"}),
        (is_instance_p(bool), {"type": "boolean"}),
        (is_instance_p(int, float), {"type": ["integer", "number"]}),
        (is_instance_p(int, bytes), {}),
        (is_instance_p(set), {}),
        (is_list_of_p(is_int_p), {"type": "array", "items": {"type": "integer"}}),
        (is_list_of_p(is_even_p), {"type": "array"}),
        (
            is_tuple_of_p(is_int_p, is_even_p),
            {"type": "array", "prefixItems": [{"type": "integer"}, {}], "minItems": 2, "maxItems": 2},
        ),
        (
            is_dict_of_p(("a", ge_p(0))),
            {"type": "object", "minProperties": 1, "additionalProperties": {"minimum": 0}},
        ),
        (
            is_dict_of_p(("a", ge_p(0)), ("b", is_str_p)),
            {
                "type": "object",
                "minProperties": 1,
                "additionalProperties": {"anyOf": [{"minimum": 0}, {"type": "string"}]},
            },
        ),
        (is_dict_of_p(("a", is_even_p)), {"type": "object", "minProperties": 1}),
        (
            has_length_p(eq_p(3)),
            {"minLength": 3, "maxLength": 3, "minItems": 3, "maxItems": 3, "minProperties": 3, "maxProperties": 3},
        ),
        (has_length_p(ge_p(2)), {"minLength": 2, "minItems": 2, "minProperties": 2}),
        (has_length_p(gt_p(2)), {"minLength": 3, "minItems": 3, "minProperties": 3}),
        (has_length_p(lt_p(5)), {"maxLength": 4, "maxItems": 4, "maxProperties": 4}),
        (has_length_p(ge_p(-3)), {"minLength": 0, "minItems": 0, "minProperties": 0}),
        (has_length_p(lt_p(0)), {}),
        (has_length_p(ge_p(1.5)), {}),
        (has_length_p(in_p({1, 2})), {}),
        (eq_p(object()), {}),
        (is_even_p, {}),
        (ge_p(0) & is_even_p, {"minimum": 0}),
        (ge_p(0) | is_even_p, {}),
        (~is_even_p, {}),
    ],
)
def test_predicate_to_json_schema(predicate, expected):
    assert predicate_to_json_schema(predicate) == expected


def test_type_adapter():
    schema = TypeAdapter(Annotated[int, PredicateValidator(ge_p(0) & lt_p(100))]).json_schema()
    assert schema == {"type": "integer", "minimum": 0, "exclusiveMaximum": 100}


def test_model():
    class Model(BaseModel):
        x: Annotated[int, PredicateValidator(ge_p(0))]

    assert Model.model_json_schema()["properties"]["x"] == {"type": "integer", "minimum": 0, "title": "X"}


def test_predicate_does_not_overwrite_pydantic_keywords():
    schema = TypeAdapter(Annotated[list[int], PredicateValidator(is_list_of_p(ge_p(0)))]).json_schema()
    assert schema == {
        "allOf": [
            {"type": "array", "items": {"type": "integer"}},
            {"type": "array", "items": {"minimum": 0}},
        ]
    }


def test_equal_keywords_are_not_wrapped_in_allof():
    assert TypeAdapter(Annotated[str, PredicateValidator(is_str_p)]).json_schema() == {"type": "string"}
