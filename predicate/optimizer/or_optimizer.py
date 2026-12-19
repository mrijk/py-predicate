from collections.abc import Iterable
from typing import cast

from more_itertools import first

from predicate.all_predicate import AllPredicate
from predicate.always_true_predicate import AlwaysTruePredicate, always_true_p
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.eq_predicate import EqPredicate
from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.has_length_predicate import is_empty_p
from predicate.implies import implies
from predicate.in_predicate import InPredicate
from predicate.le_predicate import LePredicate
from predicate.lt_predicate import LtPredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.optimizer.helpers import MaybeOptimized, NotOptimized, Optimized, is_tautology, optimized_if_changed
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.set_predicates import IntersectsPredicate
from predicate.xor_predicate import XorPredicate


def optimize_or_predicate[T](predicate: OrPredicate[T]) -> MaybeOptimized[T]:  # noqa: C901
    from predicate.negate import negate
    from predicate.optimizer.predicate_optimizer import optimize

    match left := optimize(predicate.left), right := optimize(predicate.right):
        case _, AlwaysTruePredicate():
            return Optimized(always_true_p)  # p | True == True
        case AlwaysTruePredicate(), _:
            return Optimized(always_true_p)  # True | p == True
        case _, _ if left == right:  # p | p == p
            return Optimized(predicate=left)
        case _, _ if left == negate(right):
            return Optimized(predicate=always_true_p)  # p | ~p == True

        # ne(v) is false only at v and not_in(S) only at the members of S: all that is left is for the other side to hold there;
        # or two overlapping ranges
        case _, _ if is_tautology(left, right):
            return Optimized(always_true_p)

        case _, _ if or_of_xor := _or_of_xor_operands(left, right):
            return Optimized(optimize(or_of_xor))  # (p ^ q) | p == p | q

        case _, _ if (merged := _merged_operands(left, right)) is not None:
            return Optimized(merged)

        # recursive & optimizations
        case OrPredicate(or_left, or_right), _:
            return _match_recursive_or(or_left=or_left, or_right=or_right, right=right)
        case _, OrPredicate():
            return optimize_or_predicate(OrPredicate(right, left))

        #
        case AndPredicate(and_left_left, and_left_right), AndPredicate(and_right_left, and_right_right):
            return _match_recursive_and(
                predicate, and_left_left, and_left_right, and_right_left, and_right_right, left, right
            )
        case _, AndPredicate(and_left, and_right):
            match and_left:
                case NotPredicate(not_predicate) if not_predicate == left:  # p | (~p & q) == p | q
                    return Optimized(left | and_right)

        #
        case _, _ if implies(left, right):
            return Optimized(right)
        case _, _ if implies(right, left):
            return Optimized(left)

    return optimized_if_changed(predicate, left | right)


def _merged_operands[T](left: Predicate[T], right: Predicate[T]) -> Predicate[T] | None:
    """Return one predicate for left | right when the operands are of a kind that merge, otherwise None."""
    return first(
        (
            merged
            for merge in (_or_of_values, _or_of_bounds, _or_of_quantifiers)
            if (merged := merge(left, right)) is not None
        ),
        None,
    )


def _or_of_values[T](left: Predicate[T], right: Predicate[T]) -> Predicate[T] | None:
    """Merge eq, in, not_in and intersects operands: their values are combined in one predicate."""
    from predicate.optimizer.predicate_optimizer import optimize

    match left, right:
        case InPredicate(v1), EqPredicate(v2) if v2 not in v1 and isinstance(v1, Iterable):
            return InPredicate((*v1, v2))
        case EqPredicate(v1), InPredicate(v2) if v1 not in v2 and isinstance(v2, Iterable):
            return InPredicate((*v2, v1))
        case EqPredicate(v1), EqPredicate(v2) if v1 != v2:
            return InPredicate((v1, v2))
        case EqPredicate(v1), NotInPredicate(v2) if v1 in v2 and isinstance(v2, Iterable):
            return optimize(NotInPredicate(set(v2) - {v1}))
        case InPredicate(v1), InPredicate(v2) if (
            isinstance(v1, Iterable) and isinstance(v2, Iterable) and (v := set(v1) | set(v2))
        ):
            return optimize(InPredicate(v=v))
        case InPredicate(v1), NotInPredicate(v2) if isinstance(v1, Iterable) and isinstance(v2, Iterable):
            if v := set(v2) - (set(v1) & set(v2)):
                return optimize(NotInPredicate(v=v))
            return always_true_p
        case NotInPredicate(v1), NotInPredicate(v2) if isinstance(v1, Iterable) and isinstance(v2, Iterable):
            # not_in(A) | not_in(B) == not_in(A ∩ B)
            return optimize(NotInPredicate(v=set(v1) & set(v2)))
        case IntersectsPredicate(v1), IntersectsPredicate(v2):
            # intersects(A) | intersects(B) == intersects(A ∪ B)
            return optimize(IntersectsPredicate(v=set(v1) | set(v2)))
    return None


def _or_of_bounds[T](left: Predicate[T], right: Predicate[T]) -> Predicate[T] | None:
    """Merge an eq with a gt or lt of the same value into a ge or le, and ge | le into True when they overlap."""
    match left, right:
        case EqPredicate(v1), GtPredicate(v2) if v1 == v2:  # eq(v) | gt(v) == ge(v)
            return GePredicate(v=v1)
        case GtPredicate(v1), EqPredicate(v2) if v1 == v2:  # gt(v) | eq(v) == ge(v)
            return GePredicate(v=v1)
        case EqPredicate(v1), LtPredicate(v2) if v1 == v2:  # eq(v) | lt(v) == le(v)
            return LePredicate(v=v1)
        case LtPredicate(v1), EqPredicate(v2) if v1 == v2:  # lt(v) | eq(v) == le(v)
            return LePredicate(v=v1)
        case GePredicate(v1), LePredicate(v2) if v1 <= v2:  # ge(a) | le(b) == True when a <= b
            return always_true_p
        case LePredicate(v1), GePredicate(v2) if v2 <= v1:  # le(a) | ge(b) == True when b <= a
            return always_true_p
    return None


def _or_of_quantifiers[T](left: Predicate[T], right: Predicate[T]) -> Predicate[T] | None:
    """Merge all and any operands."""
    from predicate.optimizer.predicate_optimizer import optimize

    match left, right:
        case AllPredicate(left_all), AnyPredicate(right_any) if left_all == right_any:
            return OrPredicate(left=cast(Predicate[T], is_empty_p), right=right)
        case AnyPredicate(left_any), AllPredicate(right_all) if left_any == right_all:
            return OrPredicate(left=cast(Predicate[T], is_empty_p), right=left)
        case AnyPredicate(left_any), AnyPredicate(right_any):
            return AnyPredicate(optimize(OrPredicate(left=left_any, right=right_any)))
    return None


def _or_of_xor_operands[T](left: Predicate[T], right: Predicate[T]) -> Predicate[T] | None:
    """Return p | q for (p ^ q) | p and (p ^ q) | q, in either order, otherwise None."""
    for xor, other in ((left, right), (right, left)):
        if isinstance(xor, XorPredicate) and other in (xor.left, xor.right):  # in compares with ==, not __contains__
            return xor.left | xor.right
    return None


def _match_recursive_and[T](
    predicate: OrPredicate[T],
    and_left_left: Predicate[T],
    and_left_right: Predicate[T],
    and_right_left: Predicate[T],
    and_right_right: Predicate[T],
    left: Predicate[T],
    right: Predicate[T],
) -> MaybeOptimized[T]:
    match and_left_left, and_left_right, and_right_left, and_right_right:
        case (
            NotPredicate(left_not),
            Predicate() as q,
            Predicate() as p,
            NotPredicate(right_not),
        ) if left_not == p and right_not == q:
            return Optimized(p ^ q)  # (~p & q) | (p & ~q) == p ^ q
        case (
            Predicate() as p,
            NotPredicate(left_not),
            NotPredicate(right_not),
            Predicate() as q,
        ) if left_not == q and right_not == p:
            return Optimized(p ^ q)  # (p & ~q) | (~p & q) == p ^ q
        case _:
            return optimized_if_changed(predicate, OrPredicate(left=left, right=right))


def _match_recursive_or[T](or_left: Predicate[T], or_right: Predicate[T], right: Predicate[T]) -> MaybeOptimized[T]:
    from predicate.optimizer.predicate_optimizer import optimizations, optimize

    match optimizations(or_left | right):
        case Optimized(optimized):
            from predicate import optimize

            return Optimized(predicate=optimize(optimized | or_right))
        case _:
            match optimizations(or_right | right):
                case Optimized(optimized):
                    return Optimized(optimize(optimized | or_left))
                case _:
                    return NotOptimized()
