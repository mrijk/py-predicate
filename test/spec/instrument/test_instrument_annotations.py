import sys
from typing import Any, Literal, Protocol

import pytest

from predicate import ge_p, is_int_p
from predicate.result import unwrap
from predicate.spec.instrument import instrument
from predicate.spec.instrument.enrich import enrich_spec
from predicate.spec.spec import SpecViolationError


def test_enrich_spec_fills_args_from_annotation():
    def add(x: int, y: int) -> int:
        return x + y

    spec = {"args": {}}
    enriched = unwrap(enrich_spec(add, spec))
    assert enriched["args"] == {"x": is_int_p, "y": is_int_p}


def test_enrich_spec_keeps_existing_args():
    def add(x: int, y: int) -> int:
        return x + y

    spec = {"args": {"x": ge_p(0)}}
    enriched = unwrap(enrich_spec(add, spec))
    assert enriched["args"] == {"x": ge_p(0), "y": is_int_p}


def test_instrument_enriches_args_from_annotation():
    spec = {"args": {}}

    @instrument(spec)
    def add(x: int, y: int) -> int:
        return x + y

    assert add(2, 3) == 5

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function add failed"):
        add("not-an-int", 3)


def test_enrich_spec_fills_ret_from_annotation():
    def add(x: int, y: int) -> int:
        return x + y

    spec = {"args": {"x": is_int_p, "y": is_int_p}}
    enriched = unwrap(enrich_spec(add, spec))
    assert enriched["ret"] == is_int_p


def test_enrich_spec_keeps_existing_ret():
    def add(x: int, y: int) -> int:
        return x + y

    spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": ge_p(0)}
    enriched = unwrap(enrich_spec(add, spec))
    assert enriched["ret"] == ge_p(0)


def test_enrich_spec_no_annotation_leaves_spec_unchanged():
    def add(x, y):
        return x + y

    spec = {"args": {}}
    enriched = unwrap(enrich_spec(add, spec))
    assert enriched == {"args": {}}


def test_instrument_enriches_ret_from_annotation():
    @instrument
    def bad_add(x: int, y: int) -> int:
        return "oops"  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function bad_add failed"):
        bad_add(2, 3)


@pytest.mark.parametrize(
    "annotation, value",
    [
        (int | str, "hello"),
        (None, None),
        (Any, "anything"),
        (Literal[1, 2, 3], 2),
        (list[int], [1, 2, 3]),
        (dict[str, int], {"a": 1}),
        (tuple[int, str], (1, "hello")),
    ],
)
def test_instrument_return_type_accepts(annotation, value):
    @instrument
    def f() -> annotation:  # type: ignore[valid-type]
        return value

    assert f() == value


@pytest.mark.parametrize(
    "annotation, value",
    [
        (int | str, 3.14),
        (None, 42),
        (Literal[1, 2, 3], 4),
        (list[int], [1, "oops", 3]),
        (dict[str, int], {"a": "oops"}),
        (tuple[int, str], (1, 2)),
    ],
)
def test_instrument_return_type_rejects(annotation, value):
    @instrument
    def f() -> annotation:  # type: ignore[valid-type]
        return value

    with pytest.raises(SpecViolationError, match="Return predicate for function f failed"):
        f()


def test_instrument_quoted_annotations():
    @instrument
    def length(x: "str") -> "int":
        return len(x)

    assert length("ab") == 2

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function length failed"):
        length(1)


@pytest.mark.skipif(sys.version_info < (3, 14), reason="needs deferred evaluation of annotations (PEP 649)")
def test_instrument_forward_reference_without_future_import():
    # imported here: the module only imports on Python 3.14+, where annotations are evaluated lazily
    from spec.test_functions.forward_reference import Node

    assert isinstance(Node().child(Node()), Node)


class Closer(Protocol):
    def close(self) -> None: ...


class File:
    def close(self) -> None: ...


@instrument
def shutdown(resource: Closer) -> str:
    resource.close()
    return "closed"


def test_instrument_protocol_without_runtime_checkable_accepts_conforming_object():
    # #378: a working call is no longer rejected with a TypeError from isinstance()
    assert shutdown(File()) == "closed"


def test_instrument_protocol_without_runtime_checkable_rejects_non_conforming_object():
    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'resource' of function shutdown"):
        shutdown(3)
