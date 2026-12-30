import ast
import asyncio
import ipaddress
import logging
import os
import re
import time as time_module
import types
from collections.abc import Sized
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal
from fractions import Fraction
from inspect import Parameter
from pathlib import Path, PurePath, PureWindowsPath
from typing import (
    ForwardRef,
    SupportsAbs,
    SupportsBytes,
    SupportsComplex,
    SupportsFloat,
    SupportsIndex,
    SupportsInt,
    SupportsRound,
)

import pytest
from more_itertools import take

from generator.generate_true.helpers import assert_generated_true
from predicate import generate_true, is_instance_p


@pytest.mark.parametrize(
    "klass",
    [
        bytes,
        bytearray,
        date,
        time,
        timedelta,
        PurePath,
        Path,
        PureWindowsPath,
        os.PathLike,
        Decimal,
        Sized,
        re.Pattern,
        SupportsAbs,
        SupportsBytes,
        SupportsComplex,
        SupportsFloat,
        SupportsIndex,
        SupportsInt,
        SupportsRound,
        slice,
        range,
        time_module.struct_time,
        tzinfo,
        timezone,
        BaseException,
        Exception,
        ForwardRef,
        types.CodeType,
        ast.AST,
        ast.FunctionDef,
        ast.expr,
        ast.stmt,
        ast.TypeAlias,
        logging.LogRecord,
        logging.Logger,
        asyncio.AbstractEventLoop,
        asyncio.BaseEventLoop,
        Fraction,
        ipaddress.IPv4Address,
        ipaddress.IPv6Address,
        ipaddress.IPv4Network,
        ipaddress.IPv6Network,
        Parameter,
    ],
)
def test_generate_stdlib_type(klass):
    assert_generated_true(is_instance_p(klass))


def test_generate_date_is_not_datetime():
    assert not any(isinstance(value, datetime) for value in take(50, generate_true(is_instance_p(date))))


def test_generate_path_keeps_class():
    values = take(20, generate_true(is_instance_p(PureWindowsPath)))

    assert values
    assert all(type(value) is PureWindowsPath for value in values)


def test_generate_edge_cases():
    assert b"" in take(300, generate_true(is_instance_p(bytes)))
    assert timedelta(0) in take(5, generate_true(is_instance_p(timedelta)))
    assert PurePath() in take(300, generate_true(is_instance_p(PurePath)))


@pytest.mark.parametrize(
    ["annotation", "kind"],
    [
        pytest.param(re.Pattern[str], str, id="str"),
        pytest.param(re.Pattern[bytes], bytes, id="bytes"),
    ],
)
def test_generate_pattern_keeps_kind(annotation, kind):
    values = take(20, generate_true(is_instance_p(annotation)))

    assert values
    assert all(isinstance(value.pattern, kind) for value in values)


def test_generate_supports_index_is_only_ints():
    values = take(50, generate_true(is_instance_p(SupportsIndex)))

    assert values
    assert all(type(value) is int for value in values)


@pytest.mark.parametrize(
    ["klass", "is_usable"],
    [
        pytest.param(slice, lambda s: len(range(100)[s]) >= 0, id="slice"),
        pytest.param(time_module.struct_time, lambda t: time_module.strftime("%Y", t), id="struct_time"),
        pytest.param(tzinfo, lambda tz: datetime(2024, 1, 1, tzinfo=tz).utcoffset() is not None, id="tzinfo"),
        pytest.param(ForwardRef, lambda ref: eval(ref.__forward_arg__), id="forward_ref"),  # noqa: S307
        pytest.param(types.CodeType, lambda code: eval(code, {"x": 1}) is not ..., id="code"),  # noqa: S307
    ],
)
def test_generated_values_are_usable(klass, is_usable):
    values = take(20, generate_true(is_instance_p(klass)))

    assert values
    assert all(is_usable(value) for value in values)  # invariant over generated samples


def _ast_classes(klass=ast.AST):
    for subclass in klass.__subclasses__():
        yield subclass
        yield from _ast_classes(subclass)


# Deprecated since 3.8/3.9 (removed in 3.14) or never part of a parsed tree
_unparsed_ast_classes = {
    *("AugLoad", "AugStore", "ExtSlice", "Index", "Param", "Suite", "slice"),
    *("Num", "Str", "Bytes", "NameConstant", "Ellipsis"),
}


def test_generate_every_ast_node_class():
    missing = [
        klass.__name__
        for klass in set(_ast_classes())
        if klass.__name__ not in _unparsed_ast_classes and not take(1, generate_true(is_instance_p(klass)))
    ]

    assert missing == []


def test_generate_log_records_have_valid_messages():
    values = take(50, generate_true(is_instance_p(logging.LogRecord)))

    assert values
    assert all(isinstance(r.getMessage(), str) for r in values)


def test_generate_event_loops_are_reused():
    loops = take(20, generate_true(is_instance_p(asyncio.AbstractEventLoop)))

    assert len({id(loop) for loop in loops}) <= 3
    assert not any(loop.is_closed() for loop in loops)


@pytest.mark.parametrize("klass", [Path, os.PathLike])
def test_generate_paths_stay_inside_a_scratch_directory(klass):
    # #323: a function that deletes or overwrites its path argument must not reach the working directory
    values = take(300, generate_true(is_instance_p(klass)))

    assert all(value.is_absolute() and not value.exists() for value in values)
    assert all(any(parent.name.startswith("predicate-exercise-") for parent in value.parents) for value in values)
    assert all(value.name and value != Path.cwd() for value in values)
