import pytest

from predicate import (
    all_p,
    always_p,
    any_p,
    count_p,
    difference_p,
    eq_false_p,
    eq_p,
    eq_true_p,
    equals_set_p,
    ge_le_p,
    ge_lt_p,
    ge_p,
    gt_le_p,
    gt_lt_p,
    gt_p,
    has_length_p,
    in_p,
    intersection_p,
    intersects_p,
    is_empty_p,
    is_partition_of_p,
    is_real_subset_p,
    is_real_superset_p,
    is_subset_p,
    is_superset_p,
    le_p,
    lt_p,
    multiset_subset_p,
    ne_p,
    neg_p,
    never_p,
    not_in_p,
    pos_p,
    reduce_p,
    symmetric_difference_p,
    to_latex,
    union_p,
    zero_p,
)
from predicate.formatter.format_latex import latex_result
from predicate.implies_predicate import implies_p
from predicate.result import Error


@pytest.mark.parametrize(
    ["predicate", "expected"],
    [
        (always_p & never_p, "True \\wedge False"),
        (always_p | never_p, "True \\vee False"),
        (always_p ^ never_p, "True \\oplus False"),
        (~always_p, "\\neg True"),
        (all_p(ge_p(2)), "\\forall x \\in S, x \\ge 2"),
        (any_p(ge_p(2)), "\\exists x \\in S, x \\ge 2"),
        (count_p(predicate=ge_p(1), length_p=eq_p(1)), "\\left| \\{x \\mid x \\ge 1\\} \\right| = 1"),
        (eq_p(2), "x = 2"),
        (eq_false_p, "x = False"),
        (eq_true_p, "x = True"),
        (ge_p(2), "x \\ge 2"),
        (ge_le_p(0, 3), "0 \\le x \\le 3"),
        (ge_lt_p(0, 3), "0 \\le x \\lt 3"),
        (gt_p(2), "x \\gt 2"),
        (gt_le_p(0, 3), "0 \\lt x \\le 3"),
        (gt_lt_p(0, 3), "0 \\lt x \\lt 3"),
        (implies_p(ge_p(2)), "p \\implies x \\ge 2"),
        (in_p({2, 3, 4}), "x \\in \\{2, 3, 4\\}"),
        (not_in_p({2, 3, 4}), "x \\notin \\{2, 3, 4\\}"),
        (le_p(2), "x \\le 2"),
        (lt_p(2), "x \\lt 2"),
        (has_length_p(length_p=eq_p(2)), "\\left| x \\right| = 2"),
        (
            has_length_p(length_p=ge_p(1) & le_p(3)),
            "\\left| x \\right| \\ge 1 \\wedge \\left| x \\right| \\le 3",
        ),
        (count_p(predicate=ge_p(1), length_p=in_p({1, 2})), "\\left| \\{x \\mid x \\ge 1\\} \\right| \\in \\{1, 2\\}"),
        (
            count_p(predicate=ge_p(1), length_p=ge_p(1) | eq_p(0)),
            "\\left| \\{x \\mid x \\ge 1\\} \\right| \\ge 1 \\vee \\left| \\{x \\mid x \\ge 1\\} \\right| = 0",
        ),
        (ne_p(2), "x \\neq 2"),
        (neg_p, "x \\lt 0"),
        (pos_p, "x \\gt 0"),
        (zero_p, "x = 0"),
        (intersection_p({1, 2}, is_empty_p), "\\left| (x \\cap \\{1, 2\\}) \\right| = 0"),
        (union_p({1}, ge_p(2)), "(x \\cup \\{1\\}) \\ge 2"),
        (difference_p({1}, is_empty_p), "\\left| (x \\setminus \\{1\\}) \\right| = 0"),
        (symmetric_difference_p({1}, is_empty_p), "\\left| (x \\triangle \\{1\\}) \\right| = 0"),
        (equals_set_p({1, 2}), "\\text{set}(x) = \\{1, 2\\}"),
        (is_partition_of_p({1, 2}), "x \\text{ partitions } \\{1, 2\\}"),
        (multiset_subset_p("aab"), "\\text{multiset}(x) \\subseteq \\{a, a, b\\}"),
        (intersects_p({1}), "x \\cap \\{1\\} \\neq \\emptyset"),
        (is_real_subset_p({1, 2, 3}), "x \\subseteq \\{1, 2, 3\\}"),
        (is_subset_p({1, 2, 3}), "x \\subset \\{1, 2, 3\\}"),
        (is_real_superset_p({1, 2, 3}), "x \\supseteq \\{1, 2, 3\\}"),
        (is_superset_p({1, 2, 3}), "x \\supset \\{1, 2, 3\\}"),
    ],
)
def test_format_latex_one_level(predicate, expected):
    assert to_latex(predicate) == expected


@pytest.mark.parametrize(
    ["predicate", "expected"],
    [
        (always_p & never_p & always_p, "True \\wedge False \\wedge True"),
        (ne_p(2) & ne_p(3), "x \\neq 2 \\wedge x \\neq 3"),
    ],
)
def test_format_latex_two_levels(predicate, expected):
    assert to_latex(predicate) == expected


def test_format_latex_unknown(unknown_p):
    with pytest.raises(ValueError, match="Unknown predicate type"):
        to_latex(unknown_p)


def test_format_latex_reduce():
    def my_fn(acc, x):
        return acc + x, ge_p(0)

    predicate = reduce_p(my_fn, 0)
    result = to_latex(predicate)
    assert "reduce" in result
    assert "my_fn" in result


def _named(*names):
    from predicate.named_predicate import NamedPredicate

    return [NamedPredicate(name) for name in names]


def _expected_new_formats():
    from predicate import (
        coprime_with_p,
        divisible_by_p,
        is_close_p,
        is_factor_of_p,
        is_falsy_p,
        is_instance_p,
        is_none_p,
        is_not_none_p,
        is_truthy_p,
    )
    from predicate.implies import Implies

    p, q = _named("p", "q")
    return [
        (p, "p"),
        (p & q, "p \\wedge q"),
        (~p | q, "\\neg p \\vee q"),
        (Implies(p, q), "p \\implies q"),
        (divisible_by_p(3), "3 \\mid x"),
        (is_factor_of_p(12), "x \\mid 12"),
        (coprime_with_p(7), "\\gcd(x, 7) = 1"),
        (is_none_p, "x = \\text{None}"),
        (is_not_none_p, "x \\neq \\text{None}"),
        (is_close_p(1.5), "x \\approx 1.5"),
        (is_truthy_p, "\\text{bool}(x)"),
        (is_falsy_p, "\\neg \\text{bool}(x)"),
        (is_instance_p(int), "x \\in \\text{int}"),
        (is_instance_p(int, str), "x \\in \\text{int} \\cup \\text{str}"),
    ]


@pytest.mark.parametrize("predicate, expected", _expected_new_formats())
def test_format_latex_named_and_number_theory(predicate, expected):
    assert to_latex(predicate) == expected


def test_format_latex_result_nested_unknown_is_an_error(unknown_p):
    assert isinstance(latex_result(~unknown_p), Error)
