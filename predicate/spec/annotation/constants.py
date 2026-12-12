"""What the annotation predicates recognize: origins of the typing constructs and a depth limit."""

import collections.abc
import sys
import types
from typing import (
    Final,
    TypeGuard,
    Union,
)

type_narrowing_origins: frozenset[object] = frozenset({TypeGuard})


if sys.version_info >= (3, 13):  # pragma: no cover
    from typing import TypeIs

    type_narrowing_origins |= {TypeIs}


union_origins: frozenset[object] = frozenset({Union, types.UnionType})


# Abstract collections whose single type argument is the item type; typing.Sequence etc. have the same origins
item_collection_origins: frozenset[object] = frozenset(
    {
        collections.abc.Collection,
        collections.abc.MutableSequence,
        collections.abc.MutableSet,
        collections.abc.Reversible,
        collections.abc.Sequence,
        collections.abc.Set,
    }
)


mapping_origins: frozenset[object] = frozenset({collections.abc.Mapping, collections.abc.MutableMapping})


# Random predicates of depth 10 can be so large that generating values for them takes seconds
MAX_PREDICATE_DEPTH: Final = 5
