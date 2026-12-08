from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final

from more_itertools import first_true

from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.compile_predicate import CompiledPredicate
from predicate.count_predicate import CountPredicate
from predicate.divisibility_predicate import CoprimeWithPredicate, DivisibleByPredicate, IsFactorOfPredicate
from predicate.eq_predicate import EqPredicate
from predicate.formatter.helpers import match_arguments
from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.helpers import fn_name, join_as_str
from predicate.implies import Implies
from predicate.implies_predicate import ImpliesPredicate
from predicate.in_predicate import InPredicate
from predicate.is_close_predicate import IsClosePredicate
from predicate.is_falsy_predicate import IsFalsyPredicate
from predicate.is_instance_predicate import IsInstancePredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.is_truthy_predicate import IsTruthyPredicate
from predicate.le_predicate import LePredicate
from predicate.lt_predicate import LtPredicate
from predicate.named_predicate import NamedPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate
from predicate.reduce_predicate import ReducePredicate
from predicate.result import Error, Ok, Result, sequence, unwrap
from predicate.set_operation_predicates import (
    DifferencePredicate,
    IntersectionPredicate,
    SymmetricDifferencePredicate,
    UnionPredicate,
)
from predicate.set_predicates import (
    EqualsSetPredicate,
    IntersectsPredicate,
    IsPartitionOfPredicate,
    IsRealSubsetPredicate,
    IsRealSupersetPredicate,
    IsSubsetPredicate,
    IsSupersetPredicate,
    MultisetSubsetPredicate,
)
from predicate.xor_predicate import XorPredicate


def set_to_latex_set(v: Iterable[object]) -> str:
    return f"\\{{{join_as_str(v)}\\}}"


type LatexResult = Result[str, ValueError]
type Formatter = Callable[..., LatexResult]  # (parameter, *match arguments of the predicate) -> LaTeX


def latex_result(predicate: Predicate[Any], parameter: str = "x") -> LatexResult:
    """Format predicate as LaTeX: an Error for a predicate type that has no LaTeX form."""
    if isinstance(predicate, CompiledPredicate):
        return latex_result(predicate.predicate, parameter)
    # The most specific registered class wins, like a class pattern in a match
    if formatter := first_true(map(_FORMATTERS.get, type(predicate).__mro__)):
        return formatter(parameter, *match_arguments(predicate))
    return Error(ValueError(f"Unknown predicate type {predicate}"))


def to_latex(predicate: Predicate[Any], parameter: str = "x") -> str:
    """Format predicate as LaTeX; raise a ValueError for a predicate type that has no LaTeX form."""
    return unwrap(latex_result(predicate, parameter))


def _const(latex: str) -> Formatter:
    return lambda _parameter: Ok(latex)


def _compare(symbol: str) -> Formatter:
    return lambda parameter, v: Ok(f"{parameter} {symbol} {v}")


def _between(lower_symbol: str, upper_symbol: str) -> Formatter:
    return lambda parameter, lower, upper: Ok(f"{lower} {lower_symbol} {parameter} {upper_symbol} {upper}")


def _set_operation(symbol: str, suffix: str = "") -> Formatter:
    return lambda parameter, v: Ok(f"{parameter} {symbol} {set_to_latex_set(v)}{suffix}")


def _apply_to_result(symbol: str) -> Formatter:
    """Format the inner predicate over the result of the set operation, e.g. |(x ∩ S)| = 0."""
    return lambda parameter, v, predicate: latex_result(
        predicate, parameter=f"({parameter} {symbol} {set_to_latex_set(v)})"
    )


def _in_set(symbol: str) -> Formatter:
    def format_in(parameter: str, v: object) -> LatexResult:
        if isinstance(v, Iterable):
            return Ok(f"{parameter} {symbol} {set_to_latex_set(v)}")
        return Error(ValueError(f"{symbol} needs an iterable, got {v!r}"))

    return format_in


def _infix(symbol: str) -> Formatter:
    return lambda parameter, left, right: sequence([latex_result(left, parameter), latex_result(right, parameter)]).map(
        lambda sides: f"{sides[0]} {symbol} {sides[1]}"
    )


def _quantifier(symbol: str) -> Formatter:
    return lambda parameter, inner: latex_result(inner).map(lambda latex: f"{symbol} {parameter} \\in S, {latex}")


def _count(parameter: str, predicate: Predicate[Any], length_p: Predicate[Any]) -> LatexResult:
    return latex_result(predicate).and_then(
        lambda inner: latex_result(HasLengthPredicate(length_p), parameter=f"\\{{x \\mid {inner}\\}}")
    )


def _text(name: str) -> str:
    return f"\\text{{{name.replace('_', '\\_')}}}"


def _instance_of(parameter: str, klasses: Iterable[type]) -> LatexResult:
    return Ok(f"{parameter} \\in {' \\cup '.join(_text(klass.__name__) for klass in klasses)}")


def _reduce(_parameter: str, fn: Callable[..., Any], initial: object) -> LatexResult:
    return Ok(rf"\text{{reduce}}({fn_name(fn)}, {initial!r})")


_FORMATTERS: Final[Mapping[type, Formatter]] = {
    AllPredicate: _quantifier("\\forall"),
    AlwaysFalsePredicate: _const("False"),
    AlwaysTruePredicate: _const("True"),
    AndPredicate: _infix("\\wedge"),
    AnyPredicate: _quantifier("\\exists"),
    CountPredicate: _count,
    EqPredicate: _compare("="),
    GePredicate: _compare("\\ge"),
    GeLePredicate: _between("\\le", "\\le"),
    GeLtPredicate: _between("\\le", "\\lt"),
    GtLePredicate: _between("\\lt", "\\le"),
    GtLtPredicate: _between("\\lt", "\\lt"),
    GtPredicate: _compare("\\gt"),
    CoprimeWithPredicate: lambda parameter, n: Ok(f"\\gcd({parameter}, {n}) = 1"),
    DivisibleByPredicate: lambda parameter, n: Ok(f"{n} \\mid {parameter}"),
    Implies: _infix("\\implies"),
    IsClosePredicate: lambda parameter, target, _rel_tol, _abs_tol: Ok(f"{parameter} \\approx {target}"),
    IsFactorOfPredicate: lambda parameter, n: Ok(f"{parameter} \\mid {n}"),
    IsFalsyPredicate: lambda parameter: Ok(f"\\neg \\text{{bool}}({parameter})"),
    IsInstancePredicate: _instance_of,
    IsNonePredicate: lambda parameter: Ok(f"{parameter} = \\text{{None}}"),
    IsNotNonePredicate: lambda parameter: Ok(f"{parameter} \\neq \\text{{None}}"),
    IsTruthyPredicate: lambda parameter: Ok(f"\\text{{bool}}({parameter})"),
    NamedPredicate: lambda _parameter, name, _v: Ok(name),
    HasLengthPredicate: lambda parameter, length_p: latex_result(length_p, parameter=f"\\left| {parameter} \\right|"),
    ImpliesPredicate: lambda _parameter, p: latex_result(p).map(lambda inner: f"p \\implies {inner}"),
    InPredicate: _in_set("\\in"),
    IntersectsPredicate: _set_operation("\\cap", " \\neq \\emptyset"),
    IntersectionPredicate: _apply_to_result("\\cap"),
    UnionPredicate: _apply_to_result("\\cup"),
    DifferencePredicate: _apply_to_result("\\setminus"),
    SymmetricDifferencePredicate: _apply_to_result("\\triangle"),
    EqualsSetPredicate: lambda parameter, v: Ok(f"\\text{{set}}({parameter}) = {set_to_latex_set(v)}"),
    IsPartitionOfPredicate: lambda parameter, v: Ok(f"{parameter} \\text{{ partitions }} {set_to_latex_set(v)}"),
    MultisetSubsetPredicate: lambda parameter, v: Ok(
        f"\\text{{multiset}}({parameter}) \\subseteq {set_to_latex_set(v.elements())}"
    ),
    IsRealSubsetPredicate: _set_operation("\\subseteq"),
    IsSubsetPredicate: _set_operation("\\subset"),
    IsRealSupersetPredicate: _set_operation("\\supseteq"),
    IsSupersetPredicate: _set_operation("\\supset"),
    LePredicate: _compare("\\le"),
    LtPredicate: _compare("\\lt"),
    NePredicate: _compare("\\neq"),
    NotInPredicate: _in_set("\\notin"),
    NotPredicate: lambda parameter, child: latex_result(child, parameter).map(lambda inner: f"\\neg {inner}"),
    OrPredicate: _infix("\\vee"),
    XorPredicate: _infix("\\oplus"),
    ReducePredicate: _reduce,
}
