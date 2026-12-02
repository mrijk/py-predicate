from collections.abc import Callable

from predicate.all_predicate import AllPredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.not_predicate import NotPredicate
from predicate.optimizer.helpers import MaybeOptimized, NotOptimized, Optimized
from predicate.or_predicate import OrPredicate
from predicate.predicate import Predicate
from predicate.xor_predicate import XorPredicate


def optimize_not_predicate[T](predicate: NotPredicate[T]) -> MaybeOptimized[T]:
    from predicate.negate import negate
    from predicate.optimizer.predicate_optimizer import optimize

    # ~~p == p
    match predicate.predicate:
        case NotPredicate(not_predicate):
            return Optimized(optimize(not_predicate))

    match optimized := optimize(predicate.predicate):
        # ~all_p(p) == any_p(~p) and ~any_p(p) == all_p(~p), only when ~p simplifies:
        # optimize_any_predicate and optimize_all_predicate turn them back into ~all_p(p) and ~any_p(p) otherwise
        case AllPredicate(inner) | AnyPredicate(inner) if (negated := negate(inner)) != NotPredicate(inner):
            dual = AnyPredicate if isinstance(optimized, AllPredicate) else AllPredicate
            return Optimized(dual(predicate=negated))
        case AndPredicate(left, right):
            return _de_morgan(predicate=predicate, optimized=optimized, left=left, right=right, dual=OrPredicate)
        case OrPredicate(left, right):
            return _de_morgan(predicate=predicate, optimized=optimized, left=left, right=right, dual=AndPredicate)
        case XorPredicate(left, right):
            return _not_xor(left=left, right=right)

    negated = negate(optimized)
    return Optimized(negated) if negated != predicate else NotOptimized()  # ~x that doesn't simplify is unchanged


def _de_morgan[T](
    predicate: NotPredicate[T],
    optimized: Predicate[T],
    left: Predicate[T],
    right: Predicate[T],
    dual: Callable[..., Predicate[T]],
) -> MaybeOptimized[T]:
    """Optimize ~(left & right) or ~(left | right), where dual is the other operator: Or for And, And for Or."""
    from predicate.negate import negate

    match left, right:
        case _, NotPredicate(not_predicate):
            return Optimized(dual(left=negate(left), right=not_predicate))  # ~(p & ~q) => ~p | q, ~(p | ~q) => ~p & q
        case NotPredicate(not_predicate), _:
            return Optimized(dual(left=not_predicate, right=negate(right)))  # ~(~p & q) => p | ~q, ~(~p | q) => p & ~q
        case _:
            return Optimized(negate(optimized)) if optimized != predicate.predicate else NotOptimized()


def _not_xor[T](left: Predicate[T], right: Predicate[T]) -> MaybeOptimized[T]:
    match left, right:
        case NotPredicate(not_predicate), _:  # ~(~p ^ q) == p ^ q
            return Optimized(XorPredicate(left=not_predicate, right=right))
        case _, NotPredicate(not_predicate):  # ~(p ^ ~q) == p ^ q
            return Optimized(XorPredicate(left=left, right=not_predicate))
        case _:  # ~(p ^ q) == ~p ^ q
            return Optimized(XorPredicate(left=NotPredicate(predicate=left), right=right))
