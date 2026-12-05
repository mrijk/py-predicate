import sys
from collections import Counter, OrderedDict, defaultdict
from collections.abc import Callable, Container, Hashable, Iterable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import PurePath
from types import ModuleType
from typing import Annotated, Any, Protocol, TypeGuard, get_origin, override
from uuid import UUID

from predicate import always_false_p
from predicate.ge_predicate import ge_p
from predicate.has_length_predicate import has_length_p
from predicate.helpers import join_with_or
from predicate.implements_protocol_predicate import implements_protocol_p
from predicate.predicate import Explanation, Predicate


def _is_instance(x: object, klass: type) -> bool:
    if issubclass(klass, Protocol):
        return implements_protocol_p(klass)(x)
    return isinstance(x, klass)


@dataclass
class IsInstancePredicate[T](Predicate[T]):
    """A predicate class that models the 'isinstance' predicate."""

    instance_klass: Annotated[tuple[type, ...], has_length_p(ge_p(1))]

    def __call__(self, x: object) -> TypeGuard[T]:
        # This is different from standard Python behavior: a False/True value is not an int!
        if isinstance(x, bool) and self.instance_klass[0] is int:
            return False
        if (origin := get_origin(self.instance_klass[0])) is not None:
            return isinstance(x, origin)
        try:
            return isinstance(x, self.instance_klass)
        except TypeError:
            # isinstance() refuses a protocol that isn't @runtime_checkable: check its members instead (#378)
            return any(_is_instance(x, klass) for klass in self.instance_klass)

    def __repr__(self) -> str:
        name = self.instance_klass[0].__name__
        return f"is_{name}_p"

    @override
    @property
    def klass(self) -> type:
        return self.instance_klass  # type: ignore

    @override
    def explain_failure(self, x: T) -> Explanation:
        klasses = join_with_or([klass.__name__ for klass in self.instance_klass])

        return {"reason": f"{x} is not an instance of type {klasses}"}


def is_instance_p[T](*klass: type[T]) -> IsInstancePredicate[T]:
    """Return True if value is an instance of one of the classes, otherwise False."""
    return IsInstancePredicate(instance_klass=klass)


is_bool_p = is_instance_p(bool)
"""Returns True if the value is a bool, otherwise False."""

is_bytearray_p = is_instance_p(bytearray)
"""Returns True if the value is a bytearray, otherwise False."""

is_callable_p: IsInstancePredicate[Callable[..., Any]] = is_instance_p(Callable)  # type: ignore[arg-type]
"""Returns True if the value is a callable, otherwise False."""

is_complex_p: IsInstancePredicate[complex] = is_instance_p(complex)
"""Returns True if the value is a complex, otherwise False."""

is_container_p: IsInstancePredicate[Container[Any]] = is_instance_p(Container)  # type: ignore[type-abstract]
"""Returns True if the value is a container (list, set, tuple, etc.), otherwise False."""

is_datetime_p = is_instance_p(datetime)
"""Returns True if the value is a datetime, otherwise False."""

is_counter_p = is_instance_p(Counter)
"""Returns True if the value is a collections.Counter, otherwise False."""

is_defaultdict_p = is_instance_p(defaultdict)
"""Returns True if the value is a collections.defaultdict, otherwise False."""

is_dict_p: IsInstancePredicate[dict[Any, Any]] = is_instance_p(dict)
"""Returns True if the value is a dict, otherwise False."""

is_ordered_dict_p = is_instance_p(OrderedDict)
"""Returns True if the value is a collections.OrderedDict, otherwise False."""

is_float_p: IsInstancePredicate[float] = is_instance_p(float)
"""Returns True if the value is a float, otherwise False."""

is_hashable_p: IsInstancePredicate[Hashable] = is_instance_p(Hashable)  # type: ignore[type-abstract]
"""Returns True if the value is hashable, otherwise False."""

is_iterable_p: IsInstancePredicate[Iterable[Any]] = is_instance_p(Iterable)  # type: ignore[type-abstract]
"""Returns True if the value is an Iterable, otherwise False."""

is_int_p: IsInstancePredicate[int] = is_instance_p(int)
"""Returns True if the value is an integer, otherwise False."""

is_list_p: IsInstancePredicate[list[Any]] = is_instance_p(list)
"""Returns True if the value is a list, otherwise False."""

is_predicate_p: IsInstancePredicate[Predicate[Any]] = is_instance_p(Predicate)  # type: ignore[type-abstract]
"""Returns True if the value is a predicate, otherwise False."""

is_range_p = is_instance_p(range)
"""Returns True if the value is a range, otherwise False."""

is_set_p = is_instance_p(set)
"""Returns True if the value is a set, otherwise False."""

is_set_like_p: IsInstancePredicate[AbstractSet[Any]] = is_instance_p(AbstractSet)  # type: ignore[type-abstract]
"""Returns True if the value is a collections.abc.Set (set, frozenset, dict_keys, dict_items, ...), otherwise False."""

is_str_p: IsInstancePredicate[str] = is_instance_p(str)
"""Returns True if the value is a str, otherwise False."""

is_tuple_p = is_instance_p(tuple)
"""Returns True if the value is a tuple, otherwise False."""

is_uuid_p = is_instance_p(UUID)
"""Returns True if the value is a UUID, otherwise False."""

is_bytes_p = is_instance_p(bytes)
"""Returns True if the value is bytes, otherwise False."""

is_date_p = is_instance_p(date)
"""Returns True if the value is a date (or datetime), otherwise False."""

if sys.version_info >= (3, 15):
    is_frozendict_p = is_instance_p(frozendict)  # noqa: F821
    """Returns True if the value is a frozendict, otherwise False."""

    is_sentinel_p = is_instance_p(sentinel)  # noqa: F821
    """Returns True if the value is a sentinel, otherwise False."""
else:
    is_frozendict_p = always_false_p
    is_sentinel_p = always_false_p

if sys.version_info >= (3, 14):
    from string.templatelib import Template

    is_template_p = is_instance_p(Template)
    """Returns True if the value is a t-string Template, otherwise False."""
else:
    is_template_p = always_false_p

is_frozenset_p = is_instance_p(frozenset)
"""Returns True if the value is a frozenset, otherwise False."""

is_mapping_p: IsInstancePredicate[Mapping[Any, Any]] = is_instance_p(Mapping)  # type: ignore[type-abstract]
"""Returns True if the value is a Mapping (dict, etc.), otherwise False."""

is_module_p = is_instance_p(ModuleType)
"""Returns True if the value is a module, otherwise False."""

is_path_p = is_instance_p(PurePath)
"""Returns True if the value is a pathlib.Path (or any PurePath subclass), otherwise False."""

is_sequence_p: IsInstancePredicate[Sequence[Any]] = is_instance_p(Sequence)  # type: ignore[type-abstract]
"""Returns True if the value is a Sequence (list, tuple, str, etc.), otherwise False."""

is_time_p = is_instance_p(time)
"""Returns True if the value is a time, otherwise False."""

is_timedelta_p = is_instance_p(timedelta)
"""Returns True if the value is a timedelta, otherwise False."""
