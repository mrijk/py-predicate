import keyword
import sys
from datetime import datetime
from inspect import Parameter, Signature, isfunction, signature
from types import FrameType, ModuleType
from typing import Any, TypeVar
from uuid import UUID

import pytest
from more_itertools import consume, first, take

from predicate import (
    all_p,
    eq_p,
    exercise,
    fn_p,
    ge_p,
    generate_true,
    is_bool_p,
    is_datetime_p,
    is_dict_p,
    is_float_p,
    is_frozendict_p,
    is_instance_p,
    is_int_p,
    is_sentinel_p,
    is_str_p,
    is_template_p,
)
from predicate.generator.generate_predicate import generate_in_predicates, generate_not_in_predicates
from predicate.generator.helpers import (
    generate_anys,
    generate_datetimes,
    generate_floats,
    generate_ints,
    generate_strings,
    ignore_unknown_kwargs,
    random_anys,
    random_callable_objects,
    random_frames,
    random_functions,
    random_named_tuple_instances,
    random_predicates,
    random_signatures,
    random_supports,
    random_type_vars,
    random_values_of_type,
    with_parameters,
)


def test_random_anys():
    anys = take(10, random_anys())

    all_any = all_p(is_bool_p | is_datetime_p | is_float_p | is_int_p | is_str_p | is_dict_p)

    assert all_any(anys)


def test_random_functions():
    functions = take(10, random_functions())

    assert functions
    assert all(callable(f) and f.__name__ != "<lambda>" for f in functions)
    assert all(0 <= len(signature(f).parameters) <= 5 for f in functions)


def test_random_signatures_have_no_keyword_names():
    # the names come from [a-z]{2,3}, which includes keywords like 'as': inspect.Parameter rejects them
    signatures = take(2000, random_signatures(ge_p(10)))

    assert not any(keyword.iskeyword(name) for sig in signatures for name in sig.parameters)


def test_random_callable_objects():
    objects = take(10, random_callable_objects())

    assert objects
    assert all(callable(obj) and not isfunction(obj) for obj in objects)
    assert all(0 <= len(signature(obj).parameters) <= 5 for obj in objects)


if sys.version_info >= (3, 15):

    def test_random_frozendicts():
        from predicate.generator.helpers import random_frozendicts

        dicts = take(10, random_frozendicts())

        all_frozendicts = all_p(is_frozendict_p)

        assert first(dicts) == frozendict()  # noqa: F821
        assert all_frozendicts(dicts)

    def test_random_sentinels():
        from predicate.generator.helpers import random_sentinels

        sentinels = take(10, random_sentinels())

        assert all_p(is_sentinel_p)(sentinels)


if sys.version_info >= (3, 14):

    def test_random_templates():
        from predicate.generator.helpers import random_templates

        templates = take(10, random_templates())

        assert all_p(is_template_p)(templates)


@pytest.mark.parametrize("klass", [bool, datetime, int, float, str])
def test_random_values_of_type(klass):
    values = take(10, random_values_of_type(klass))

    all_of_klass = all_p(is_instance_p(klass))

    assert all_of_klass(values)


def test_random_values_of_type_any():
    values = take(10, random_values_of_type(Any))

    all_any = all_p(is_bool_p | is_datetime_p | is_float_p | is_int_p | is_str_p | is_dict_p)

    assert all_any(values)


@pytest.mark.parametrize("generate", [generate_ints, generate_anys])
def test_generate_with_unsatisfiable_predicate_ends(generate):
    # No random value is ever equal to this one, so filtering must give up instead of looping forever
    assert list(generate(eq_p("never generated"))) == []


def test_random_values_of_type_uuid():
    values = take(10, random_values_of_type(UUID))

    assert values
    assert all(isinstance(value, UUID) for value in values)


def test_random_values_of_type_object():
    # every value is an object, so object accepts what Any does
    assert len(take(10, random_values_of_type(object))) == 10


def test_random_values_of_type_unknown():
    with pytest.raises(ValueError, match="No generator found for <class 'complex'"):
        take(10, random_values_of_type(complex))


@pytest.mark.parametrize("generator", [generate_in_predicates, generate_not_in_predicates])
def test_random_in_predicates_are_not_empty(generator):
    # An empty in_p() has no type, so its false values were of any type and broke lt_p(0) & co
    values = take(50, generator(max_depth=3, klass=int))

    assert values
    assert all(predicate.v for predicate in values)  # invariant over generated samples


def test_random_predicates_of_any_accept_any_value():
    values = [0, "a", None, 1.5, [1], datetime(2020, 1, 1)]
    predicates = take(200, random_predicates(klass=Any))

    assert predicates
    # invariant over generated samples
    assert all(predicate(value) in (True, False) for predicate in predicates for value in values)


def test_random_named_tuple_instances_is_exercisable():
    # klass is constrained to named tuple classes, so exercising never passes e.g. object
    consume(exercise(random_named_tuple_instances, None, 20))


def test_ignore_unknown_kwargs_is_exercisable():
    # the argument is constrained to singledispatch functions, so exercising never passes a plain function
    consume(exercise(ignore_unknown_kwargs, None, 20))


def test_random_frames():
    frames = take(30, random_frames())

    assert all(isinstance(frame, FrameType) for frame in frames)
    assert len({len(list(_frame_chain(frame))) for frame in frames}) > 1  # frames of different depths


def _frame_chain(frame):
    while frame:
        yield frame
        frame = frame.f_back


def test_generate_true_is_instance_frame():
    values = take(5, generate_true(is_instance_p(FrameType)))

    assert values
    assert all(isinstance(frame, FrameType) for frame in values)


def test_exercise_gives_each_call_a_fresh_module(monkeypatch):
    def identity(module: ModuleType) -> ModuleType:
        return module

    # Even a fresh module must not share a name with a loaded one: instrument_module looks it up by name.
    loaded = first(generate_true(is_instance_p(ModuleType)))
    monkeypatch.setitem(sys.modules, loaded.__name__, loaded)
    modules = [result for _, result in exercise(identity, n=5, seed=27)]

    assert len(set(modules)) == 5
    for module in modules:
        assert module.__name__ not in sys.modules
        assert any(isfunction(f) and f.__module__ == module.__name__ for f in vars(module).values())


def test_random_values_of_type_is_exercisable():
    # klass is limited to the classes there are values for, so exercising never passes e.g. type
    consume(exercise(random_values_of_type, None, 30))


def test_with_parameters_leaves_out_what_does_not_fit():
    sig = Signature([Parameter("a", Parameter.POSITIONAL_OR_KEYWORD)])
    # "a" is in use, and a parameter without a default can't follow one with a default
    result = with_parameters(
        sig,
        Parameter("a", Parameter.KEYWORD_ONLY),
        Parameter("b", Parameter.POSITIONAL_OR_KEYWORD, default=1),
        Parameter("c", Parameter.POSITIONAL_OR_KEYWORD),
        Parameter("d", Parameter.KEYWORD_ONLY),
    )
    assert list(result.parameters) == ["a", "b", "d"]


def test_with_parameters_is_exercisable():
    consume(exercise(with_parameters, None, 30))


def test_filtering_generators_end_when_no_value_satisfies():
    never = fn_p(lambda x: False)
    assert list(generate_floats(never)) == []
    assert list(generate_datetimes(never)) == []
    assert list(generate_strings(never)) == []
    assert list(random_supports(str)) == []  # no random number, bytes, ... implements str


def test_random_type_vars():
    type_vars = take(200, random_type_vars())

    assert all(isinstance(type_var, TypeVar) for type_var in type_vars)
    assert any(not tv.__bound__ and not tv.__constraints__ for tv in type_vars)  # free
    assert any(tv.__bound__ for tv in type_vars)
    assert any(tv.__constraints__ for tv in type_vars)


def test_generate_true_is_instance_of_type_var():
    values = take(10, generate_true(is_instance_p(TypeVar)))

    assert values
    assert all(isinstance(value, TypeVar) for value in values)
