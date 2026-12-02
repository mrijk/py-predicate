from collections.abc import Iterable

from predicate.always_false_predicate import AlwaysFalsePredicate, always_false_p
from predicate.always_true_predicate import AlwaysTruePredicate, always_true_p
from predicate.and_predicate import AndPredicate
from predicate.eq_predicate import EqPredicate
from predicate.implies import implies
from predicate.in_predicate import InPredicate
from predicate.not_predicate import NotPredicate
from predicate.optimizer.helpers import MaybeOptimized, NotOptimized, Optimized, is_contradiction
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.xor_predicate import XorPredicate


def optimize_xor_predicate[T](predicate: XorPredicate[T]) -> MaybeOptimized[T]:  # noqa: C901
    from predicate.negate import negate
    from predicate.optimizer.predicate_optimizer import optimize

    match left := optimize(predicate.left), right := optimize(predicate.right):
        case _, AlwaysFalsePredicate():  # p ^ False = p
            return Optimized(left)
        case AlwaysFalsePredicate(), _:  # False ^ p = p
            return Optimized(right)
        case _, AlwaysTruePredicate():  # p ^ True = ~p
            return Optimized(optimize(~left))
        case AlwaysTruePredicate(), _:  # True ^ p = ~p
            return Optimized(optimize(~right))
        case _, _ if left == right:  # p ^ p == False
            return Optimized(always_false_p)
        case _, _ if is_contradiction(left, right):  # p ^ q == p | q when p & q is false
            return Optimized(optimize(left | right))

        case InPredicate(v1), InPredicate(v2) if isinstance(v1, Iterable) and isinstance(v2, Iterable):
            return Optimized(optimize(InPredicate(v=set(v1) ^ set(v2))))
        case InPredicate(v1), EqPredicate(v2) if isinstance(v1, Iterable):
            return Optimized(optimize(InPredicate(v=set(v1) ^ {v2})))

        # recursive & optimizations
        case XorPredicate(xor_left, xor_right), _:
            return _match_recursive_xor(xor_left=xor_left, xor_right=xor_right, right=right)
        case _, XorPredicate():
            return optimize_xor_predicate(XorPredicate(right, left))

        case _, AndPredicate(and_left, and_right):
            match and_left, and_right:
                case NotPredicate(not_predicate), _ if left == not_predicate:
                    return Optimized(OrPredicate(left=left, right=and_right))  # p ^ (~p & q) == p | q
                case _, NotPredicate(not_predicate) if left == not_predicate:
                    return Optimized(OrPredicate(left=left, right=and_left))  # p ^ (q & ~p) == p | q
                case _ if and_left == left:
                    return Optimized(AndPredicate(left=left, right=NotPredicate(and_right)))  # p ^ (p & q) = p & ~q
            return Optimized(left ^ right) if (left != predicate.left or right != predicate.right) else NotOptimized()
        case AndPredicate(), _:
            return optimize_xor_predicate(XorPredicate(left=right, right=left))

        #

        case _, OrPredicate(or_left, or_right) if left == or_left:
            return Optimized(optimize(~left & or_right))  # p ^ (p | q) = ~p & q
        case _, OrPredicate(or_left, or_right) if left == or_right:
            return Optimized(optimize(~left & or_left))  # p ^ (q | p) = ~p & q
        case OrPredicate(or_left, or_right), _ if right == or_left:
            return Optimized(optimize(or_right & ~right))  # (p | q) ^ p = q & ~p
        case OrPredicate(or_left, or_right), _ if right == or_right:
            return Optimized(optimize(or_left & ~right))  # (q | p) ^ p = q & ~p

        #

        case NotPredicate(left_p), NotPredicate(right_p):  # ~p ^ ~q == p ^ q
            return Optimized(left_p ^ right_p)
        case _, _ if left == negate(right):  # ~p ^ p == True
            return Optimized(always_true_p)
        case _, _ if implies(left, right):  # p ^ q == ~p & q when p => q
            return Optimized(optimize(~left & right))
        case _, _ if implies(right, left):  # p ^ q == p & ~q when q => p
            return Optimized(optimize(left & ~right))
        case _:
            return Optimized(left ^ right) if (left != predicate.left or right != predicate.right) else NotOptimized()


def _match_recursive_xor[T](xor_left: Predicate[T], xor_right: Predicate[T], right: Predicate[T]) -> MaybeOptimized[T]:
    from predicate.optimizer.predicate_optimizer import optimizations, optimize

    match optimizations(xor_left ^ right):
        case Optimized(optimized):
            return Optimized(predicate=optimize(optimized ^ xor_right))
        case _:
            match optimizations(xor_right ^ right):
                case Optimized(optimized):
                    return Optimized(optimize(optimized ^ xor_left))
                case _:
                    return NotOptimized()
