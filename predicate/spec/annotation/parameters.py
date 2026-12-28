"""The predicates for a function's parameters and return value."""

from inspect import Parameter, Signature
from typing import (
    Any,
    Unpack,
    get_args,
    get_origin,
)

from more_itertools import first

from predicate.all_predicate import all_p
from predicate.always_true_predicate import always_true_p
from predicate.dict_of_predicate import is_dict_of_p
from predicate.eq_predicate import eq_p
from predicate.has_length_predicate import is_empty_p
from predicate.is_instance_predicate import is_dict_p, is_str_p
from predicate.is_predicate_of_p import is_predicate_of_p
from predicate.predicate import Predicate
from predicate.spec.annotation.constants import MAX_PREDICATE_DEPTH
from predicate.spec.annotation.predicates import annotation_to_predicate


def get_return_predicate(sig: Signature) -> Predicate[Any]:
    """Return the predicate for the return annotation; without one, any result is fine."""
    return always_true_p if sig.return_annotation is sig.empty else annotation_to_predicate(sig.return_annotation)


def exercise_param_predicate(param: Parameter) -> Predicate[Any]:
    """Return the predicate exercise generates arguments from, when the spec doesn't name the parameter.

    A plain **kwargs gets no keywords: it's almost always forwarded to a callee with a fixed set of keywords, so random
    names only make the callee fail (#306). Name it in the spec to generate keywords. **kwargs: Unpack[TD] keeps its
    keywords, since TD lists them.
    """
    if param.kind == Parameter.VAR_KEYWORD and get_origin(param.annotation) is not Unpack:
        return eq_p({})  # yields {} forever; is_dict_p & is_empty_p would run out after one
    if (
        get_origin(param.annotation) is Predicate
        and isinstance(klass := first(get_args(param.annotation), None), type)
        and klass is not Any
    ):
        # generates predicates that can evaluate a klass, unlike is_predicate_p
        return is_predicate_of_p(klass, MAX_PREDICATE_DEPTH)
    return param_predicate(param)


def param_predicate(param: Parameter) -> Predicate[Any]:
    if param.kind == Parameter.VAR_KEYWORD and get_origin(param.annotation) is Unpack:
        # **kwargs: Unpack[TD] (PEP 692): the kwargs dict itself must match TD, not each of its values (#343)
        return annotation_to_predicate(first(get_args(param.annotation)))
    predicate = annotation_to_predicate(param.annotation)
    match param.kind:
        case Parameter.VAR_POSITIONAL:
            return all_p(predicate)
        case Parameter.VAR_KEYWORD:
            return is_dict_p & (is_empty_p | is_dict_of_p((is_str_p, predicate)))
        case _:
            return predicate
