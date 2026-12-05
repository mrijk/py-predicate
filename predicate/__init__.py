"""The py-predicate module."""

__version__ = "1.13.0"

from predicate.accepts_predicate import accepts_p
from predicate.all_nodes_predicate import all_nodes_p
from predicate.all_predicate import all_p
from predicate.always_false_predicate import always_false_p, never_p
from predicate.always_true_predicate import always_p, always_true_p
from predicate.analysis import are_equivalent, is_satisfiable, is_tautology
from predicate.any_predicate import any_p
from predicate.comp_predicate import comp_p
from predicate.contains_predicate import contains_p
from predicate.count_predicate import count_p, exactly_one_p, exactly_zero_p
from predicate.dict_of_predicate import is_dict_of_p
from predicate.divisibility_predicate import coprime_with_p, divisible_by_p, is_factor_of_p, multiple_of_p
from predicate.eq_predicate import eq_false_p, eq_p, eq_true_p, zero_p
from predicate.exactly_predicate import exactly_n
from predicate.exception_predicate import exception_p
from predicate.compile_predicate import compile_predicate, try_compile_predicate
from predicate.explain import explain
from predicate.float_predicates import is_integer_valued_p, is_probability_p, is_within_p
from predicate.function_predicate import as_predicate, fn_p
from predicate.fn_predicate import (
    is_even_p,
    is_finite_p,
    is_inf_p,
    is_nan_p,
    is_normal_p,
    is_odd_p,
    is_subnormal_p,
)
from predicate.formatter import to_dot, to_json, to_latex, to_yaml
from predicate.ge_predicate import ge_p, non_neg_p
from predicate.generator.generate_false import generate_false
from predicate.generator.generate_true import generate_true
from predicate.gt_predicate import gt_p, pos_p
from predicate.has_key_predicate import has_key_p
from predicate.items_predicate import has_item_p, has_items_p, is_sub_dict_of_p, is_super_dict_of_p, items_p
from predicate.keys_predicate import (
    has_any_key_p,
    has_keys_p,
    keys_p,
    only_keys_p,
    optional_keys_p,
    required_keys_p,
    same_keys_as_p,
)
from predicate.values_predicate import all_values_p, has_unique_values_p, has_value_p, values_p
from predicate.has_length_predicate import has_length_p, is_empty_p, is_not_empty_p, is_singleton_p
from predicate.has_path_predicate import has_path_p
from predicate.implements_protocol_predicate import implements_protocol_p
from predicate.implies_predicate import implies_p
from predicate.in_predicate import in_p
from predicate.is_async_predicate import is_async_p
from predicate.is_close_predicate import is_close_p
from predicate.is_falsy_predicate import is_falsy_p
from predicate.is_instance_predicate import (
    is_bool_p,
    is_bytes_p,
    is_callable_p,
    is_complex_p,
    is_container_p,
    is_date_p,
    is_counter_p,
    is_defaultdict_p,
    is_dict_p,
    is_ordered_dict_p,
    is_datetime_p,
    is_float_p,
    is_int_p,
    is_list_p,
    is_str_p,
    is_frozenset_p,
    is_hashable_p,
    is_instance_p,
    is_iterable_p,
    is_mapping_p,
    is_module_p,
    is_path_p,
    is_predicate_p,
    is_range_p,
    is_sentinel_p,
    is_sequence_p,
    is_set_like_p,
    is_set_p,
    is_template_p,
    is_time_p,
    is_timedelta_p,
    is_tuple_p,
    is_uuid_p,
    is_frozendict_p,
)
from predicate.is_lambda_predicate import is_lambda_p, is_lambda_with_signature_p
from predicate.calls_predicate import calls_p
from predicate.global_predicates import has_docstring_p, uses_global_p
from predicate.callable_kind_predicates import (
    is_async_generator_p,
    is_builtin_p,
    is_class_method_p,
    is_class_p,
    is_coroutine_function_p,
    is_decorated_p,
    is_generator_function_p,
    is_method_p,
    is_static_method_p,
)
from predicate.is_pure_predicate import is_pure_p
from predicate.signature_predicates import (
    arity_p,
    has_annotations_p,
    has_param_p,
    is_keyword_only_p,
    is_variadic_p,
    returns_type_p,
)
from predicate.is_recursive_predicate import is_mutually_recursive_p, is_recursive_p, is_tail_recursive_p
from predicate.is_partial_predicate import is_partial_p, is_partial_with_signature_p
from predicate.int_predicates import (
    bit_length_p,
    has_all_bits_p,
    has_bit_set_p,
    is_byte_p,
    is_int32_p,
    is_int64_p,
    is_uint8_p,
    popcount_p,
)
from predicate.is_named_tuple_predicate import is_named_tuple_p
from predicate.is_none_predicate import is_none_p, none_is_exception_p, none_is_true_p
from predicate.is_not_none_predicate import is_not_none_p, none_is_false_p
from predicate.is_predicate import is_p
from predicate.is_predicate_of_p import is_predicate_of_p
from predicate.is_protocol_predicate import is_protocol_p
from predicate.is_regex_predicate import is_regex_p
from predicate.is_same_predicate import is_same_p
from predicate.is_subclass_predicate import is_enum_p, is_int_enum_p, is_str_enum_p, is_subclass_p
from predicate.is_truthy_predicate import is_truthy_p
from predicate.juxt_predicate import juxt_p
from predicate.lazy_predicate import lazy_p
from predicate.le_predicate import le_p, non_pos_p
from predicate.list_of_predicate import is_list_of_p
from predicate.lt_predicate import lt_p, neg_p
from predicate.match_predicate import match_p
from predicate.mutual_recur_predicate import mutual_recur_p
from predicate.ne_predicate import ne_p
from predicate.not_in_predicate import not_in_p
from predicate.optimizer.predicate_optimizer import can_optimize, optimize
from predicate.optional_predicate import optional
from predicate.plus_predicate import plus
from predicate.and_predicate import and_p
from predicate.or_predicate import or_p
from predicate.predicate import Predicate
from predicate.xor_predicate import xor_p
from predicate.raises_predicate import raises_exception_p, raises_p
from predicate.range_predicate import ge_le_p, ge_lt_p, gt_le_p, gt_lt_p
from predicate.recur_predicate import recur_p
from predicate.reduce_predicate import reduce_p
from predicate.regex_predicate import regex_p
from predicate.repeat_predicate import repeat
from predicate.frozendict_of_predicate import is_frozendict_of_p
from predicate.frozenset_of_predicate import is_frozenset_of_p
from predicate.same_signature_predicate import same_signature_p
from predicate.set_of_predicate import is_set_of_p
from predicate.set_operation_predicates import difference_p, intersection_p, symmetric_difference_p, union_p
from predicate.set_predicates import (
    equals_set_p,
    intersects_p,
    is_partition_of_p,
    is_proper_subset_p,
    is_proper_superset_p,
    is_real_subset_p,
    is_real_superset_p,
    is_subset_p,
    is_superset_p,
    multiset_subset_p,
)
from predicate.spec.exercise import exercise
from predicate.spec.instrument import (
    instrument,
    instrument_module,
)
from predicate.spec.instrument_class import instrument_class
from predicate.spec.instrument_function import (
    is_instrumented,
    instrument_function,
    set_instrumentation,
    is_instrumentation_enabled,
)
from predicate.spec.is_valid_spec_predicate import is_valid_spec_p
from predicate.spec.spec import InvalidSpecError, Spec, SpecViolationError
from predicate.standard_predicates import (
    is_iterable_of_p,
    is_number_p,
    root_p,
    this_p,
)
from predicate.star_predicate import star
from predicate.struct_predicate import is_struct_p
from predicate.tee_predicate import tee_p
from predicate.tuple_of_predicate import is_tuple_of_p
from predicate.unique_predicate import unique_by_p, unique_p

__all__ = [
    "accepts_p",
    "has_docstring_p",
    "uses_global_p",
    "calls_p",
    "is_async_generator_p",
    "is_builtin_p",
    "is_class_method_p",
    "is_class_p",
    "is_coroutine_function_p",
    "is_decorated_p",
    "is_generator_function_p",
    "is_method_p",
    "is_static_method_p",
    "arity_p",
    "has_annotations_p",
    "has_param_p",
    "is_keyword_only_p",
    "is_variadic_p",
    "returns_type_p",
    "is_integer_valued_p",
    "is_probability_p",
    "is_within_p",
    "are_equivalent",
    "as_predicate",
    "is_satisfiable",
    "is_tautology",
    "all_nodes_p",
    "all_p",
    "always_false_p",
    "always_p",
    "always_true_p",
    "and_p",
    "any_p",
    "can_optimize",
    "compile_predicate",
    "comp_p",
    "contains_p",
    "count_p",
    "eq_false_p",
    "eq_p",
    "ends_with_p",
    "eq_true_p",
    "exactly_n",
    "exactly_one_p",
    "exactly_zero_p",
    "exception_p",
    "exercise",
    "explain",
    "fn_p",
    "ge_le_p",
    "ge_lt_p",
    "coprime_with_p",
    "divisible_by_p",
    "is_factor_of_p",
    "multiple_of_p",
    "ge_p",
    "generate_false",
    "generate_true",
    "gt_le_p",
    "gt_lt_p",
    "gt_p",
    "has_key_p",
    "has_any_key_p",
    "has_item_p",
    "has_items_p",
    "is_sub_dict_of_p",
    "is_super_dict_of_p",
    "items_p",
    "has_keys_p",
    "keys_p",
    "only_keys_p",
    "optional_keys_p",
    "required_keys_p",
    "same_keys_as_p",
    "all_values_p",
    "has_unique_values_p",
    "has_value_p",
    "values_p",
    "has_length_p",
    "has_path_p",
    "implements_protocol_p",
    "implies_p",
    "in_p",
    "difference_p",
    "equals_set_p",
    "intersection_p",
    "intersects_p",
    "instrument",
    "instrument_class",
    "instrument_function",
    "instrument_module",
    "is_instrumentation_enabled",
    "is_instrumented",
    "is_valid_spec_p",
    "InvalidSpecError",
    "Spec",
    "SpecViolationError",
    "is_alnum_p",
    "is_alpha_p",
    "is_ascii_p",
    "is_async_p",
    "is_bool_p",
    "is_bytes_p",
    "bit_length_p",
    "popcount_p",
    "has_all_bits_p",
    "has_bit_set_p",
    "is_byte_p",
    "is_int32_p",
    "is_int64_p",
    "is_uint8_p",
    "is_callable_p",
    "is_close_p",
    "is_complex_p",
    "is_container_p",
    "is_date_p",
    "is_datetime_p",
    "is_decimal_p",
    "is_digit_p",
    "is_dict_of_p",
    "is_counter_p",
    "is_defaultdict_p",
    "is_dict_p",
    "is_ordered_dict_p",
    "is_frozendict_of_p",
    "is_frozendict_p",
    "is_frozenset_of_p",
    "is_frozenset_p",
    "is_empty_p",
    "is_enum_p",
    "is_even_p",
    "is_falsy_p",
    "is_finite_p",
    "is_float_p",
    "is_hashable_p",
    "is_identifier_p",
    "is_inf_p",
    "is_instance_p",
    "is_int_enum_p",
    "is_int_p",
    "is_int_str_p",
    "is_iterable_of_p",
    "is_iterable_p",
    "is_lambda_p",
    "is_partial_p",
    "is_pure_p",
    "is_mutually_recursive_p",
    "is_recursive_p",
    "is_tail_recursive_p",
    "is_partial_with_signature_p",
    "is_lambda_with_signature_p",
    "is_list_of_p",
    "is_list_p",
    "is_named_tuple_p",
    "is_lower_p",
    "is_mapping_p",
    "is_module_p",
    "is_regex_p",
    "is_same_p",
    "is_sentinel_p",
    "is_nan_p",
    "is_normal_p",
    "is_none_p",
    "is_not_empty_p",
    "is_singleton_p",
    "is_not_none_p",
    "is_numeric_p",
    "is_number_p",
    "is_odd_p",
    "is_p",
    "is_path_p",
    "is_predicate_of_p",
    "is_predicate_p",
    "is_printable_p",
    "is_protocol_p",
    "is_range_p",
    "is_proper_subset_p",
    "is_proper_superset_p",
    "is_real_subset_p",
    "is_real_superset_p",
    "is_sequence_p",
    "is_set_of_p",
    "is_set_like_p",
    "is_set_p",
    "is_subnormal_p",
    "is_template_p",
    "is_space_p",
    "is_blank_p",
    "is_utf8_encodable_p",
    "is_latin1_p",
    "is_email_p",
    "is_url_p",
    "is_hex_p",
    "is_base64_p",
    "is_iso_date_p",
    "is_iso_datetime_p",
    "is_semver_p",
    "is_slug_p",
    "is_hostname_p",
    "is_mac_address_p",
    "is_float_str_p",
    "is_camel_case_p",
    "is_capitalized_p",
    "is_kebab_case_p",
    "is_single_line_p",
    "is_snake_case_p",
    "is_stripped_p",
    "is_str_enum_p",
    "is_str_p",
    "is_struct_p",
    "is_subclass_p",
    "is_partition_of_p",
    "multiset_subset_p",
    "symmetric_difference_p",
    "union_p",
    "is_subset_p",
    "is_superset_p",
    "is_time_p",
    "is_timedelta_p",
    "is_title_p",
    "is_truthy_p",
    "is_tuple_of_p",
    "is_tuple_p",
    "is_upper_p",
    "is_uuid_p",
    "juxt_p",
    "lazy_p",
    "le_p",
    "lt_p",
    "match_p",
    "mutual_recur_p",
    "ne_p",
    "neg_p",
    "non_neg_p",
    "non_pos_p",
    "never_p",
    "none_is_exception_p",
    "none_is_false_p",
    "none_is_true_p",
    "not_in_p",
    "optimize",
    "optional",
    "or_p",
    "plus",
    "pos_p",
    "recur_p",
    "reduce_p",
    "raises_exception_p",
    "raises_p",
    "regex_p",
    "repeat",
    "root_p",
    "same_signature_p",
    "set_instrumentation",
    "star",
    "starts_with_p",
    "tee_p",
    "this_p",
    "try_compile_predicate",
    "to_dot",
    "to_json",
    "to_latex",
    "to_yaml",
    "unique_by_p",
    "unique_p",
    "xor_p",
    "zero_p",
    "Predicate",
]

from predicate.str_predicates import (
    is_utf8_encodable_p,
    is_latin1_p,
    ends_with_p,
    is_email_p,
    is_url_p,
    is_hex_p,
    is_base64_p,
    is_iso_date_p,
    is_iso_datetime_p,
    is_semver_p,
    is_slug_p,
    is_hostname_p,
    is_mac_address_p,
    is_float_str_p,
    is_blank_p,
    is_camel_case_p,
    is_capitalized_p,
    is_kebab_case_p,
    is_single_line_p,
    is_snake_case_p,
    is_stripped_p,
    is_alnum_p,
    is_alpha_p,
    is_ascii_p,
    is_decimal_p,
    is_digit_p,
    is_identifier_p,
    is_int_str_p,
    is_lower_p,
    is_numeric_p,
    is_printable_p,
    is_space_p,
    is_title_p,
    is_upper_p,
    starts_with_p,
)
