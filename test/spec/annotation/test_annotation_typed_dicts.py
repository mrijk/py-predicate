import collections
from threading import Thread
from typing import NamedTuple, NotRequired, Required, TypedDict, TypeVar, Unpack
from unittest.mock import create_autospec

import pytest
import typing_extensions
from more_itertools import take

from predicate import exercise, generate_false, generate_true, instrument_function, is_instance_p, is_int_p, is_struct_p
from predicate.spec.annotation import annotation_to_predicate
from predicate.spec.annotation.predicates import _expanding
from predicate.spec.instrument import instrument
from predicate.spec.spec import SpecViolationError
from spec.test_functions.typed_dicts_postponed import Options

NamedTupleT = TypeVar("NamedTupleT", bound=NamedTuple)


class Point(NamedTuple):
    x: int
    y: int


class Movie(TypedDict):
    title: str


class ExtensionsMovie(typing_extensions.TypedDict):
    title: str


Pair = collections.namedtuple("Pair", "a b")
TYPE_OF_ANNOTATIONS = [type[NamedTuple], type[NamedTupleT], type[TypedDict], type[typing_extensions.TypedDict]]


@pytest.mark.parametrize(
    "annotation, value",
    [
        (type[NamedTuple], Point),
        (type[NamedTuple], Pair),
        (type[NamedTupleT], Point),
        (type[TypedDict], Movie),
        (type[TypedDict], ExtensionsMovie),
        (type[typing_extensions.TypedDict], Movie),
        (type[typing_extensions.TypedDict], ExtensionsMovie),
    ],
)
def test_annotation_to_predicate_type_of_named_tuple_and_typed_dict_accepts(annotation, value):
    assert annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize(
    "annotation, value",
    [
        (type[NamedTuple], tuple),
        (type[NamedTuple], Point(1, 2)),
        (type[NamedTuple], dict),
        (type[NamedTupleT], tuple),
        (type[TypedDict], dict),
        (type[TypedDict], {"title": "x"}),
        (type[typing_extensions.TypedDict], dict),
    ],
)
def test_annotation_to_predicate_type_of_named_tuple_and_typed_dict_rejects(annotation, value):
    assert not annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize("annotation", TYPE_OF_ANNOTATIONS)
def test_generate_type_of_named_tuple_and_typed_dict_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(predicate)))


@pytest.mark.parametrize("annotation", TYPE_OF_ANNOTATIONS)
def test_generate_is_instance_of_type_of_named_tuple_and_typed_dict_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(is_instance_p(annotation))))


def test_exercise_type_of_named_tuple(exercised):
    def fields(cls: type[NamedTuple]) -> tuple[str, ...]:
        return cls._fields

    assert len(exercised(fields)) == 5


class Config(TypedDict):
    name: str
    debug: bool


class PartialConfig(TypedDict, total=False):
    level: int
    tag: Required[str]


class Tree(TypedDict):
    value: int
    children: list["Tree"]


TYPED_DICT_ANNOTATIONS = [Config, PartialConfig, Tree, Options, Config | None]


@pytest.mark.parametrize(
    "annotation, value",
    [
        (Config, {"name": "x", "debug": False}),
        (PartialConfig, {"tag": "a"}),
        (PartialConfig, {"tag": "a", "level": 1}),
        (Tree, {"value": 1, "children": []}),
        (Tree, {"value": 1, "children": [{"value": 2, "children": []}]}),
        (Options, {"name": "x"}),
        (Options, {"name": "x", "verbose": True}),
        (Config | None, None),
        (Config | None, {"name": "x", "debug": True}),
    ],
)
def test_annotation_to_predicate_typed_dict_accepts(annotation, value):
    assert annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize(
    "annotation, value",
    [
        (Config, {"name": "x"}),
        (Config, {"name": 1, "debug": False}),
        (Config, {"name": "x", "debug": True, "extra": 1}),
        (Config, None),
        (PartialConfig, {}),
        (PartialConfig, {"level": 1}),
        (PartialConfig, {"tag": "a", "level": "x"}),
        (Tree, {"value": 1}),
        (Options, {"verbose": True}),
        (Options, {"name": "x", "verbose": 1}),
        (Config | None, {}),
    ],
)
def test_annotation_to_predicate_typed_dict_rejects(annotation, value):
    assert not annotation_to_predicate(annotation)(value)


@pytest.mark.parametrize("annotation", TYPED_DICT_ANNOTATIONS)
def test_generate_true_typed_dict_satisfies_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert all(predicate(value) for value in take(10, generate_true(predicate)))


@pytest.mark.parametrize("annotation", TYPED_DICT_ANNOTATIONS)
def test_generate_false_typed_dict_violates_predicate(annotation):
    predicate = annotation_to_predicate(annotation)

    # generated samples, one invariant
    assert not any(predicate(value) for value in take(10, generate_false(predicate)))


def test_exercise_typed_dict_argument_and_return(exercised):
    def rename(config: Config, name: str) -> Config:
        return config | {"name": name}

    assert len(exercised(rename)) == 5


def test_instrument_typed_dict_return():
    @instrument
    def make() -> Config:
        return {"name": "x", "debug": False}

    assert make() == {"name": "x", "debug": False}


def test_exercise_spec_annotated_function():
    def double(x: int) -> int:
        return x * 2

    instrumented = instrument_function(exercise, {"args": {}})

    assert len(list(instrumented(double, {"args": {}}))) > 0


def test_typed_dict_expansion_is_per_thread():
    class XOnly(TypedDict):
        x: int

    from_thread = []
    with _expanding(XOnly):
        thread = Thread(target=lambda: from_thread.append(annotation_to_predicate(XOnly)))
        thread.start()
        thread.join()

        assert annotation_to_predicate(XOnly)({"x": "a"})  # this thread is mid-expansion: only checked to be a dict

    assert from_thread[0]({"x": 1})
    assert not from_thread[0]({"x": "a"})  # the other thread isn't: the full struct check


class ParserOptions(TypedDict, total=False):
    max_errors: int
    level: str


class NamedOptions(TypedDict):
    name: str
    debug: NotRequired[bool]


def test_exercise_unpack_typed_dict_kwargs(exercised):
    def parse(sql: str, **opts: Unpack[ParserOptions]) -> str:
        return sql

    spy = create_autospec(parse, side_effect=parse)

    assert len(exercised(spy, n=10)) == 10
    # seeded samples, one invariant: every generated call passes kwargs that fit ParserOptions
    assert all(annotation_to_predicate(ParserOptions)(call.kwargs) for call in spy.call_args_list)


def test_exercise_unpack_typed_dict_required_key(exercised):
    def describe(**opts: Unpack[NamedOptions]) -> str:
        return opts["name"]

    assert len(exercised(describe)) == 5


def test_instrument_unpack_typed_dict_kwargs():
    @instrument
    def parse(**opts: Unpack[ParserOptions]) -> int:
        return len(opts)

    assert parse(max_errors=3) == 1
    with pytest.raises(SpecViolationError, match="parameter 'opts'"):
        parse(max_errors="three")
    with pytest.raises(SpecViolationError, match="parameter 'opts'"):
        parse(unknown=1)


def test_generate_struct_without_required_keys():
    predicate = is_struct_p(optional={"n": is_int_p})

    values = take(20, generate_true(predicate))

    assert len(values) == 20
