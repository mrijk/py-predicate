import asyncio
import io
import ipaddress
import logging
import os
import sys
from collections import Counter
from collections.abc import (
    Callable,
    Collection,
    Container,
    Hashable,
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    MutableSet,
    Reversible,
    Sequence,
    Set,
    Sized,
)
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal
from fractions import Fraction
from functools import cache
from inspect import Parameter, Signature
from time import struct_time
from types import CodeType, FrameType, ModuleType
from typing import Any, ForwardRef, TypeVar
from uuid import UUID

from predicate.generator.helpers import (
    random_bools,
    random_bytearrays,
    random_bytes,
    random_callables,
    random_complex_numbers,
    random_containers,
    random_counters,
    random_dates,
    random_datetimes,
    random_decimals,
    random_dicts,
    random_exceptions,
    random_floats,
    random_frames,
    random_frozensets,
    random_hashables,
    random_ints,
    random_ios,
    random_iterables,
    random_lists,
    random_log_records,
    random_loggers,
    random_modules,
    random_parameters,
    random_paths,
    random_predicates,
    random_sets,
    random_signatures,
    random_sized,
    random_strings,
    random_text_ios,
    random_times,
    random_tuples,
    random_type_vars,
)
from predicate.generator.random_stdlib import (
    random_code_objects,
    random_event_loops,
    random_forward_refs,
    random_fractions,
    random_ipv4_addresses,
    random_ipv4_networks,
    random_ipv6_addresses,
    random_ipv6_networks,
    random_ranges,
    random_slices,
    random_struct_times,
    random_timedeltas,
    random_tzinfos,
    random_uuids,
)
from predicate.predicate import Predicate


@cache
def get_type_registry() -> dict[Any, Callable[[], Iterator[Any]]]:
    type_registry: dict[Any, Callable[[], Iterator[Any]]] = {
        Callable: random_callables,
        Container: random_containers,
        Hashable: random_hashables,
        Iterable: random_iterables,
        # Abstract collections map to the builtin that implements them
        Collection: random_iterables,
        Sequence: random_lists,
        Reversible: random_lists,
        MutableSequence: random_lists,
        Set: random_sets,
        MutableSet: random_sets,
        Mapping: random_dicts,
        Counter: random_counters,
        MutableMapping: random_dicts,
        Predicate: random_predicates,
        UUID: random_uuids,
        FrameType: random_frames,
        ModuleType: random_modules,
        Signature: random_signatures,
        TypeVar: random_type_vars,
        bool: random_bools,
        complex: random_complex_numbers,
        bytearray: random_bytearrays,
        bytes: random_bytes,
        date: random_dates,
        Decimal: random_decimals,
        slice: random_slices,
        Fraction: random_fractions,
        ipaddress.IPv4Address: random_ipv4_addresses,
        ipaddress.IPv6Address: random_ipv6_addresses,
        ipaddress.IPv4Network: random_ipv4_networks,
        ipaddress.IPv6Network: random_ipv6_networks,
        Parameter: random_parameters,
        logging.LogRecord: random_log_records,
        logging.Logger: random_loggers,
        asyncio.AbstractEventLoop: random_event_loops,
        asyncio.BaseEventLoop: random_event_loops,
        io.IOBase: random_ios,
        io.TextIOBase: random_text_ios,
        range: random_ranges,
        struct_time: random_struct_times,
        tzinfo: random_tzinfos,
        timezone: random_tzinfos,
        BaseException: random_exceptions,
        Exception: random_exceptions,
        ForwardRef: random_forward_refs,
        CodeType: random_code_objects,
        Sized: random_sized,
        datetime: random_datetimes,
        os.PathLike: random_paths,
        time: random_times,
        timedelta: random_timedeltas,
        dict: random_dicts,
        float: random_floats,
        list: random_lists,
        int: random_ints,
        set: random_sets,
        frozenset: random_frozensets,
        str: random_strings,
        tuple: random_tuples,
    }

    if sys.version_info >= (3, 15):
        from predicate.generator.helpers import random_frozendicts, random_sentinels

        type_registry[frozendict] = random_frozendicts  # noqa: F821
        type_registry[sentinel] = random_sentinels  # noqa: F821

    if sys.version_info >= (3, 14):
        from string.templatelib import Template

        from predicate.generator.helpers import random_templates

        type_registry[Template] = random_templates

    return type_registry
