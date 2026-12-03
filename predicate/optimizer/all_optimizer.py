from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate, always_true_p
from predicate.any_predicate import AnyPredicate
from predicate.has_length_predicate import is_empty_p
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.not_predicate import NotPredicate
from predicate.optimizer.helpers import MaybeOptimized, Optimized, optimized_if_changed


def optimize_all_predicate[T](predicate: AllPredicate[T]) -> MaybeOptimized[T]:
    from predicate.optimizer.predicate_optimizer import optimize

    match optimized := optimize(predicate.predicate):
        case AlwaysTruePredicate():  # no TypeError for a non-iterable any more: all_p(...) raised one
            return Optimized(always_true_p)
        case AlwaysFalsePredicate():
            return Optimized(is_empty_p)
        case NotPredicate(not_predicate):
            return Optimized(NotPredicate(predicate=AnyPredicate(predicate=not_predicate)))
        case IsNotNonePredicate():
            return Optimized(NotPredicate(predicate=AnyPredicate(predicate=IsNonePredicate())))

    return optimized_if_changed(predicate, AllPredicate(predicate=optimized))
