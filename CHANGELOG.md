# CHANGELOG.md


## 1.13.0

Features:

- new predicate is_recursive_p checks if a function calls itself (#404); mutual recursion is excluded
- new predicate is_mutually_recursive_p checks if a function calls itself through other functions (#405)
- new predicate is_tail_recursive_p checks if all of its calls to itself are tail calls
- new predicates divisible_by_p (alias multiple_of_p), coprime_with_p and is_factor_of_p (#406)
- new predicates is_byte_p (alias is_uint8_p), is_int32_p and is_int64_p for fixed-width integer ranges (#406)
- new predicates has_bit_set_p and has_all_bits_p (#406)
- new predicates popcount_p and bit_length_p test the number of set bits and the bit length of an integer (#406)
- new signature predicates for callables: arity_p (takes a number or a predicate, e.g. `arity_p(ge_p(2))`), has_param_p,
  is_variadic_p, is_keyword_only_p, has_annotations_p and returns_type_p (#403)
- new kind-of-callable predicates: is_coroutine_function_p, is_generator_function_p, is_async_generator_p, is_method_p,
  is_class_method_p, is_static_method_p, is_builtin_p, is_class_p and is_decorated_p (#403)
- new predicate calls_p(name) checks if a function calls a function or method by that name (#403)
- new predicates uses_global_p(name) and has_docstring_p (#403)
- new predicates is_set_like_p, intersection_p, union_p, difference_p, symmetric_difference_p, equals_set_p, multiset_subset_p and is_partition_of_p for sets (#411)
- new predicates is_proper_subset_p and is_proper_superset_p, aliases of is_real_subset_p and is_real_superset_p (#411)
- new predicate is_singleton_p tests if an iterable has exactly one element (#411)
- exercise supports `snapshot` for callable classes: `fn` and `fn_p` receive `old`, as for functions

Changes:

- exercise: a missing or invalid spec is raised when `exercise` is called, not on the first iteration
- exercise_function and exercise_class share one implementation

## 1.12.0

Features:

- purity analysis: new is_pure_p (with transitive impurity, reasons and categories) and a purity report CLI with sandboxed
  `--exercise`, flaky detection, `--failed`, CI gates, JSON output and excludes
- Hypothesis integration: from_predicate, given_predicate, from_spec and given_spec
- Pydantic PredicateValidator (also available as `predicate.pydantic`) with JSON Schema generation
- new string predicate contains_p, and case and whitespace string predicates
- is_int_str_p checks strings using Python int conversion
- new iterable uniqueness predicates
- non_neg_p and non_pos_p comparison shortcuts include zero
- float conveniences: is_integer_valued_p, is_within_p and is_probability_p
- generate_true and generate_false for recur_p, CompPredicate, CompiledPredicate, Implies, IsSamePredicate, AcceptsPredicate,
  IsValidSpecPredicate and is_partial_p
- explain_failure for set, recur, lazy, this, root and accepts predicates; Explanation type alias for explain results
- exercise checks the values yielded by a generator against its Iterator[T] return annotation (#263)
- py.typed marker (PEP 561); strict mypy
- graphviz is an optional dependency

Breaking changes:

- recur_p and mutual_recur_p: the `predicate_0` argument is replaced by a plain `empty: bool = True` (the result for empty
  input; a predicate could never be applied to a missing element)
- is_same is private
- Predicate is an abstract base class
- and_p, or_p and xor_p return their concrete types
- is_close_p only accepts non-negative rel_tol and abs_tol

Fixes:

- generate_true hanging for gt_p, ge_p, lt_p and le_p with bounds far from 0 (#441)
- generate_true and generate_false no longer loop forever when no value exists, e.g. for set_of, count, match, exactly,
  struct, frozendict_of, has_key, xor, is_list_of_p of an unsatisfiable repeat (#454) and is_dict_of_p() (#455)
- generate_false yields nothing for all_p and is_list_of_p of an always-true predicate (#388)
- is_normal_p false-value generation getting stuck on infinities before reaching NaN and subnormal values
- exercise and instrument: @contextmanager functions (#326), and only contextlib-wrapped generators are treated as context
  managers (#456)
- exercise: parameters that do not fit, protocol, abstract class, union and unhashable arguments, and keywords as generated
  names; a missing ret accepts any result
- accepts_p for or_p, xor_p and in_p; xor optimizer rule for p ^ (~p & q); overlapping ranges, ne(v), tautologies and
  contradictions are optimized
- to_latex passes the parameter through compound and set predicates
- eq_p and ne_p explain_failure use the repr of x; CompPredicate.explain_failure explains fn(x)
- IsSamePredicate.explain_failure compares truth tables

## Earlier entries still listed as Unreleased (shipped in 1.9 to 1.11)

Features:

- new type check predicate is_frozendict_p (Python 3.15+, always False on older versions)
- generator support for frozenset, frozendict, sentinel and template
- new type check predicate is_template_p (Python 3.14+, always False on older versions)
- new predicates is_normal_p and is_subnormal_p
- new predicates is_frozenset_of_p and is_frozendict_of_p
- new type check predicate is_module_p
- new type check predicate is_sentinel_p (Python 3.15+, always False on older versions)
- new optional Spec key ret_name to rename the return value passed to fn (avoids clashes with a 'ret' parameter)

Breaking changes:

- instrument raises SpecViolationError instead of ValueError, exercise raises SpecViolationError or InvalidSpecError
  instead of AssertionError
- exercise raises InvalidSpecError when no values satisfying pre can be generated

Fixes:

- annotation_to_predicate handles Never, NoReturn and LiteralString
- default return predicate in get_return_spec checks nested types (e.g. list[int] checks its items)
- annotation_to_predicate follows the PEP 484 numeric tower: float accepts int, complex accepts float and int

## 1.7.0

Features:

- decorator (as_predicate) to turn existing function into a predicate

## 1.6.0

Features:

- export ends_with_p, starts_with_p, is_digit_p, is_numeric_p, is_printable_p, is_space_p from main namespace
- async function support for fn_p and reduce_p

## 1.5.0

Features:

- new juxt_p that handles juxtaposition of predicates
- new type check predicates: is_bytes_p, is_date_p, is_frozenset_p, is_mapping_p, is_number_p, is_path_p, is_sequence_p, is_time_p, is_timedelta_p
- async support for exercise
- generator support for is_hashable_p
- implies-based optimization in xor_optimizer
- optimize le_p & le_p and lt_p & lt_p in and_optimizer

Bugfixes:

- fix exercise for predicates with generic Iterable annotation
- fix DeprecationWarning for _UnionGenericAlias in generate_is_subclass
- fix mixed types handling in class_from_set and add size guard in InPredicate.__eq__
- report which path step failed in has_path_p explain_failure
- include function name in comp_p repr
- fix imports of is_bool_p, is_dict_p, is_list_p, zero_p from __init__

## 1.4.0

Features:

- new convenience predicates none_is_false_p, none_is_exception and none_is_true_p to handle None values
- new is_p to handle 'is' comparisons
- new recur_p to create recursive predicates
- new mutual_recur_p to create mutual recursive predicates
- match_p now also accepts predicates that act on iterables

## 1.3.0

Features:

- in_p predicate now works for all container classes (list, dict, tuple, range, etc)
- is_subclass_p to test if a class is a subclass of another class
- is_enum_p, is_int_enum_p and is_str_enum_p as special predicates of is_subclass_p
- count_p to test if an iterable has a number (also a predicate) of elements that satisfy a predicate
- improved LaTeX formatting

Breaking changes:

- in_p used to convert its parameters to a set. Now it only accepts a container class.

## 1.2.0

Features:

- Implementation of exercise
- Many improvements to implies_p
- First implementation of instrument for run-time checking functions against predicates

## 1.1.0

Features:

- Values for generators that create iterables, can now be restricted with a predicate
- Explain message for is_instance_p (for example is_int_p, is_str_p, etc.) has been improved
- Added generators for is_even_p and is_odd_p
- generate_false for has_length_p now generates different lengths

Breaking changes:
- None

Bugfixes:
- is_set_of now only accepts sets
