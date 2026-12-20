import sys
from typing import Any, Literal, Protocol

import pytest

from predicate import is_int_p
from predicate.result import unwrap
from predicate.spec.instrument import instrument
from predicate.spec.instrument.enrich import enrich_spec
from predicate.spec.spec import Spec, SpecViolationError


def test_enrich_spec_fills_args_from_annotation() -> None:
    def add(x: int, y: int) -> int:
        return x + y

    spec: Spec = {"args": {}}
    enriched = unwrap(enrich_spec(add, spec))
    assert "x" in enriched["args"]
    assert "y" in enriched["args"]


def test_enrich_spec_keeps_existing_args() -> None:
    def add(x: int, y: int) -> int:
        return x + y

    spec: Spec = {"args": {"x": is_int_p}}
    enriched = unwrap(enrich_spec(add, spec))
    assert enriched["args"]["x"] is is_int_p
    assert "y" in enriched["args"]


def test_instrument_enriches_args_from_annotation() -> None:
    spec: Spec = {"args": {}}

    @instrument(spec)
    def add(x: int, y: int) -> int:
        return x + y

    assert add(2, 3) == 5

    with pytest.raises(SpecViolationError, match="Parameter predicate for parameter 'x' of function add failed"):
        add("not-an-int", 3)


def test_enrich_spec_fills_ret_from_annotation() -> None:
    def add(x: int, y: int) -> int:
        return x + y

    spec: Spec = {"args": {"x": is_int_p, "y": is_int_p}}
    enriched = unwrap(enrich_spec(add, spec))
    assert "ret" in enriched


def test_enrich_spec_keeps_existing_ret():
    def add(x: int, y: int) -> int:
        return x + y

    spec = {"args": {"x": is_int_p, "y": is_int_p}, "ret": is_int_p}
    enriched = unwrap(enrich_spec(add, spec))
    assert enriched["ret"] is is_int_p


def test_enrich_spec_no_annotation_leaves_spec_unchanged() -> None:
    def add(x, y):
        return x + y

    spec: Spec = {"args": {}}
    enriched = unwrap(enrich_spec(add, spec))
    assert "ret" not in enriched


def test_instrument_enriches_ret_from_annotation():
    @instrument
    def bad_add(x: int, y: int) -> int:
        return "oops"  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function bad_add failed"):
        bad_add(2, 3)


def test_instrument_union_return_type_ok():
    @instrument
    def f(x: int) -> int | str:
        return "hello"

    assert f(1) == "hello"


def test_instrument_union_return_type_fails():
    @instrument
    def f(x: int) -> int | str:
        return 3.14  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function f failed"):
        f(1)


def test_instrument_none_return_type_ok():
    @instrument
    def f(x: int) -> None:
        pass

    assert f(1) is None


def test_instrument_none_return_type_fails():
    @instrument
    def f(x: int) -> None:
        return 42  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function f failed"):
        f(1)


def test_instrument_any_return_type():
    @instrument
    def f(x: int) -> Any:
        return "anything"

    assert f(1) == "anything"


def test_instrument_literal_return_type_ok():
    @instrument
    def f(x: int) -> Literal[1, 2, 3]:
        return 2  # type: ignore

    assert f(1) == 2


def test_instrument_literal_return_type_fails():
    @instrument
    def f(x: int) -> Literal[1, 2, 3]:
        return 4  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function f failed"):
        f(1)


def test_instrument_list_return_type_ok():
    @instrument
    def f() -> list[int]:
        return [1, 2, 3]

    assert f() == [1, 2, 3]


def test_instrument_list_return_type_fails():
    @instrument
    def f() -> list[int]:
        return [1, "oops", 3]  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function f failed"):
        f()


def test_instrument_dict_return_type_ok():
    @instrument
    def f() -> dict[str, int]:
        return {"a": 1}

    assert f() == {"a": 1}


def test_instrument_dict_return_type_fails():
    @instrument
    def f() -> dict[str, int]:
        return {"a": "oops"}  # type: ignore

    with pytest.raises(SpecViolationError, match="Return predicate for function f failed"):
        f()


def test_instrument_tuple_return_type_ok():
    @instrument
    def f() -> tuple[int, str]:
        return (1, "hello")

    assert f() == (1, "hello")


def test_instrument_tuple_return_type_fails():
    @instrument
    def f() -> tuple[int, str]:
        return (1, 2)  # type: ignore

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
    from spec.test_functions.forward_reference import Node

    assert isinstance(Node().child(Node()), Node)


def test_instrument_protocol_without_runtime_checkable():
    # #378: a working call is no longer rejected with a TypeError from isinstance()
    class Closer(Protocol):
        def close(self) -> None: ...

    class File:
        def close(self) -> None: ...

    @instrument
    def shutdown(resource: Closer) -> str:
        resource.close()
        return "closed"

    assert shutdown(File()) == "closed"
    with pytest.raises(SpecViolationError):
        shutdown(3)
