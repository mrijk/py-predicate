"""Make exercise reproducible: the generators all draw from the random module, so seed that while they run."""

import random
from collections.abc import Iterator
from contextlib import contextmanager


def new_seed() -> int:
    return random.randrange(2**32)  # noqa: S311


@contextmanager
def seeded(seed: int) -> Iterator[None]:
    """Run the block with the random module seeded, then put its state back: the caller's own randomness is untouched."""
    outer = random.getstate()
    random.seed(seed)
    try:
        yield
    finally:
        random.setstate(outer)
