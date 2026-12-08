from functools import singledispatch
from typing import Any

from predicate import (
    always_false_p,
    always_true_p,
    is_falsy_p,
    is_none_p,
    is_not_none_p,
    is_truthy_p,
)
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.eq_predicate import EqPredicate
from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.has_length_predicate import HasLengthPredicate, is_empty_p, is_not_empty_p
from predicate.in_predicate import InPredicate
from predicate.is_falsy_predicate import IsFalsyPredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.is_truthy_predicate import IsTruthyPredicate
from predicate.le_predicate import LePredicate
from predicate.lt_predicate import LtPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.predicate import Predicate, SupportsComparison


@singledispatch
def negate[T](predicate: Predicate[T]) -> Predicate[T]:
    """Return the negation of a predicate."""
    return NotPredicate(predicate=predicate)


@negate.register(NotPredicate)
def negate_is_not[T](predicate: NotPredicate[T]) -> Predicate[T]:
    return predicate.predicate


@negate.register
def negate_is_false(_predicate: AlwaysFalsePredicate) -> Predicate[Any]:
    return always_true_p


@negate.register
def negate_is_true(_predicate: AlwaysTruePredicate) -> Predicate[Any]:
    return always_false_p


@negate.register(IsFalsyPredicate)
def negate_is_falsy[T](_predicate: IsFalsyPredicate[T]) -> Predicate[T]:
    return is_truthy_p


@negate.register(IsTruthyPredicate)
def negate_is_truthy[T](_predicate: IsTruthyPredicate[T]) -> Predicate[T]:
    return is_falsy_p


@negate.register(EqPredicate)
def negate_eq[T](predicate: EqPredicate[T]) -> Predicate[T]:
    return NePredicate(v=predicate.v)


@negate.register(NePredicate)
def negate_ne[T](predicate: NePredicate[T]) -> Predicate[T]:
    return EqPredicate(v=predicate.v)


@negate.register(GtPredicate)
def negate_gt[T: SupportsComparison](predicate: GtPredicate[T]) -> Predicate[T]:
    return LePredicate(v=predicate.v)


@negate.register(GePredicate)
def negate_ge[T: SupportsComparison](predicate: GePredicate[T]) -> Predicate[T]:
    return LtPredicate(v=predicate.v)


@negate.register(InPredicate)
def negate_in[T](predicate: InPredicate[T]) -> Predicate[T]:
    return NotInPredicate(v=predicate.v)


@negate.register(NotInPredicate)
def negate_not_in[T](predicate: NotInPredicate[T]) -> Predicate[T]:
    return InPredicate(v=predicate.v)


@negate.register(LtPredicate)
def negate_lt[T: SupportsComparison](predicate: LtPredicate[T]) -> Predicate[T]:
    return GePredicate(v=predicate.v)


@negate.register(LePredicate)
def negate_le[T: SupportsComparison](predicate: LePredicate[T]) -> Predicate[T]:
    return GtPredicate(v=predicate.v)


@negate.register(IsNonePredicate)
def negate_is_none[T](_predicate: IsNonePredicate[T]) -> Predicate[T]:
    return is_not_none_p


@negate.register(IsNotNonePredicate)
def negate_is_not_none[T](_predicate: IsNotNonePredicate[T]) -> Predicate[T]:
    return is_none_p


@negate.register(HasLengthPredicate)
def negate_has_length(predicate: HasLengthPredicate[Any]) -> Predicate[Any]:
    match predicate.length_p:
        case EqPredicate(v) if v == 0:
            return is_not_empty_p
        case GePredicate(v) if v == 1:
            return is_empty_p
        case GtPredicate(v) if v == 0:
            return is_empty_p
        case _:
            return NotPredicate(predicate=predicate)
