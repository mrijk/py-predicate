from collections.abc import Iterable
from typing import Any

from predicate.helpers import join_as_str


def set_to_str(v: Iterable[Any]) -> str:
    return f"{{{join_as_str(v)}}}"
