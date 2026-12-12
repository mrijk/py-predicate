from predicate.spec.annotation.constants import union_origins
from predicate.spec.annotation.parameters import exercise_param_predicate, get_return_predicate, param_predicate
from predicate.spec.annotation.predicates import annotation_to_predicate
from predicate.spec.annotation.type_arg import type_arg_predicate

__all__ = [
    "annotation_to_predicate",
    "exercise_param_predicate",
    "get_return_predicate",
    "param_predicate",
    "type_arg_predicate",
    "union_origins",
]
