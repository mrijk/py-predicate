"""Generators of values of standard-library types; they need nothing else from the generator helpers."""

import ast
import asyncio
import atexit
import ipaddress
import random
import re
import sys
import types
from collections.abc import Iterator
from datetime import timedelta, timezone, tzinfo
from enum import Enum, Flag
from fractions import Fraction
from functools import reduce
from operator import or_
from time import gmtime, struct_time
from typing import Any, Final, ForwardRef
from uuid import UUID, uuid4

from more_itertools import repeatfunc


def random_uuids() -> Iterator[UUID]:
    yield from repeatfunc(uuid4)


_MAX_UUID: Final = 2**128 - 1


def random_uuids_between(lower: int = 0, upper: int = _MAX_UUID) -> Iterator[UUID]:
    """Return uuids whose int lies in lower..upper (both inclusive), the order of uuids; none if the range is empty."""
    lower, upper = max(lower, 0), min(upper, _MAX_UUID)  # a UUID's int is 0..2**128 - 1
    if lower <= upper:
        yield from repeatfunc(lambda: UUID(int=random.randint(lower, upper)))


def random_enum_members(klass: type[Enum]) -> Iterator[Enum]:
    members = list(klass)
    if not members:
        return
    if issubclass(klass, Flag):
        # Flags are meant to be combined, so also yield random combinations, including the empty flag
        yield from repeatfunc(lambda: reduce(or_, random.sample(members, random.randint(0, len(members))), klass(0)))
    else:
        yield from repeatfunc(random.choice, None, members)


def random_timedeltas() -> Iterator[timedelta]:
    yield timedelta(0)
    # ponytail: seconds range of about ±100 years, add day/microsecond extremes if functions need them
    yield from repeatfunc(lambda: timedelta(seconds=random.uniform(-3e9, 3e9)))


_simple_patterns: Final = (r"", r"a", r"\d+", r"[a-z]*", r"^\w+$", r"(ab|cd)?", r".", r"x{2,3}")


def random_patterns(kind: type = str) -> Iterator[re.Pattern[Any]]:
    patterns = [pattern if kind is str else pattern.encode() for pattern in _simple_patterns]
    yield from repeatfunc(lambda: re.compile(random.choice(patterns)))


def random_slices() -> Iterator[slice]:
    small = list(range(-5, 6))
    steps = [None, *(n for n in small if n)]  # step 0 raises ValueError on use
    while True:
        yield slice(random.choice([None, *small]), random.choice([None, *small]), random.choice(steps))


def random_ranges() -> Iterator[range]:
    while True:
        yield range(random.randint(-10, 10), random.randint(-10, 10), random.choice([1, 2, 3, -1, -2]))


def random_struct_times() -> Iterator[struct_time]:
    # 1970..2100, so time.mktime and strftime accept them on every platform
    while True:
        yield gmtime(random.randint(0, 4_102_444_800))


def random_tzinfos() -> Iterator[tzinfo]:
    yield timezone.utc
    while True:
        yield timezone(timedelta(minutes=random.randint(-23 * 60, 23 * 60)))


def random_forward_refs() -> Iterator[ForwardRef]:
    names = ["int", "str", "float", "bool", "bytes", "list[int]", "dict[str, int]", "int | None"]
    while True:
        yield ForwardRef(random.choice(names))


def random_code_objects() -> Iterator[types.CodeType]:
    sources = ["0", "x", "x + 1", "[i for i in range(3)]", "'a' * 2", "None"]
    while True:
        yield compile(random.choice(sources), "<generated>", "eval")


# Valid on every supported Python (3.12+); together they contain nearly every concrete ast node class
_AST_SNIPPETS: Final = (
    "import os\nfrom a import b as c\nglobal g\nassert x, 'msg'\ntype T[U, *Ts, **P] = int",
    "def f(a, b=1, /, *args, c: int = 2, **kw) -> int:\n    'doc'\n    x = y = a + b\n    x += 1\n"
    "    z = [i * 2 for i in a if i] + [*a] + list(i for i in a) + list({i for i in a})\n"
    "    return {k: v for k, v in kw.items()}",
    "for i in range(3):\n    if i and not x or i < 2 or i in y or i is None:\n        continue\nwhile False:\n    break",
    "with open(p) as fh:\n    pass\ntry:\n    raise ValueError(x)\nexcept ValueError as e:\n    del e\nfinally:\n    pass",
    "try:\n    pass\nexcept* OSError:\n    pass",
    "async def g():\n    async with x as y:\n        await y\n    async for z in y:\n        yield z\n"
    "def h():\n    def i():\n        nonlocal x\n    yield from x",
    "class C(B, metaclass=M):\n    attr: int = 1\n    @property\n    def p(self):\n        return lambda q: q[1:2]",
    "match x:\n    case [1, *rest]:\n        pass\n    case {'k': v}:\n        pass\n    case P(a=1) | None:\n        pass",
    "f'{x!r:>10}'\n(a := 1)\nb if c else d\n-a + ~b - +c\n{1, 2}\n[1, 2]\n{1: 2}\n"
    "a / b // c % d ** e @ f << g >> h & i | j ^ k\na == b != c < d <= e > f >= g not in h is not i",
)


def random_ast_nodes(klass: type[ast.AST] = ast.AST) -> Iterator[ast.AST]:
    """Yield nodes from parsed snippets that are instances of klass, e.g. ast.FunctionDef or ast.expr."""
    # Template strings (t"...") only parse on 3.14+
    snippets = (*_AST_SNIPPETS, "t'{x}'") if sys.version_info >= (3, 14) else _AST_SNIPPETS
    nodes = [node for snippet in snippets for node in ast.walk(ast.parse(snippet)) if isinstance(node, klass)]
    nodes += [
        node
        for node in (
            ast.parse("x", mode="eval"),
            ast.parse("()->int", mode="func_type"),
            ast.parse("x", mode="single"),
            *ast.parse("x = 1  # type: ignore", type_comments=True).type_ignores,
        )
        if isinstance(node, klass)
    ]
    if not nodes:
        return  # deprecated classes such as ast.Index or ast.Param never appear in a parsed tree
    while True:
        yield random.choice(nodes)


_event_loops: list[asyncio.AbstractEventLoop] = []


def random_event_loops() -> Iterator[asyncio.AbstractEventLoop]:
    # ponytail: a small pool, reused for every value and closed at exit, so generating doesn't leak sockets
    if not _event_loops:
        _event_loops.extend(asyncio.new_event_loop() for _ in range(3))
        atexit.register(lambda: [loop.close() for loop in _event_loops])
    while True:
        yield random.choice(_event_loops)


def random_ipv4_addresses() -> Iterator[ipaddress.IPv4Address]:
    yield from (ipaddress.IPv4Address(0), ipaddress.IPv4Address("127.0.0.1"))
    while True:
        yield ipaddress.IPv4Address(random.getrandbits(32))


def random_ipv6_addresses() -> Iterator[ipaddress.IPv6Address]:
    yield from (ipaddress.IPv6Address(0), ipaddress.IPv6Address("::1"))
    while True:
        yield ipaddress.IPv6Address(random.getrandbits(128))


def random_ipv4_networks() -> Iterator[ipaddress.IPv4Network]:
    while True:
        yield ipaddress.IPv4Network((random.getrandbits(32), random.randint(0, 32)), strict=False)


def random_ipv6_networks() -> Iterator[ipaddress.IPv6Network]:
    while True:
        yield ipaddress.IPv6Network((random.getrandbits(128), random.randint(0, 128)), strict=False)


def random_fractions() -> Iterator[Fraction]:
    yield from (Fraction(0), Fraction(1, 3), Fraction(-7, 2))
    while True:
        yield Fraction(random.randint(-1000, 1000), random.randint(1, 1000))
