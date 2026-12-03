from predicate.always_false_predicate import always_false_p
from predicate.eq_predicate import EqPredicate
from predicate.in_predicate import InPredicate
from predicate.optimizer.helpers import MaybeOptimized, optimize_membership


def optimize_in_predicate[T](predicate: InPredicate[T]) -> MaybeOptimized[T]:
    return optimize_membership(predicate.v, empty=always_false_p, single=EqPredicate)
