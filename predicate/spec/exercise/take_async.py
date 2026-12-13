"""Take items from an async iterable."""

from collections.abc import AsyncIterable, Sequence
from typing import Annotated

from predicate.ge_predicate import ge_p


async def take_async[T](values: AsyncIterable[T], n: Annotated[int, ge_p(0)]) -> Sequence[T]:
    """Return the first n items of an async iterable, like take()."""
    items: list[T] = []
    iterator = aiter(values)
    while len(items) < n:  # checked before pulling an item, so n == 0 doesn't consume an endless iterable
        try:
            items.append(await anext(iterator))
        except StopAsyncIteration:
            break
    return items
