from predicate.always_true_predicate import always_true_p
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.optimizer.helpers import MaybeOptimized, optimize_membership


def optimize_not_in_predicate[T](predicate: NotInPredicate[T]) -> MaybeOptimized[T]:
    return optimize_membership(predicate.v, empty=always_true_p, single=NePredicate)
