from predicate.result import Error, Ok, collect, sequence


def describe(result):
    match result:
        case Ok(value):
            return f"ok {value}"
        case Error(error):
            return f"error {error}"


def test_result_match():
    assert describe(Ok(1)) == "ok 1"
    assert describe(Error("boom")) == "error boom"


def test_collect():
    assert collect({"a": Ok(1), "b": Ok(2)}) == Ok({"a": 1, "b": 2})
    assert collect({"a": Ok(1), "b": Error("x"), "c": Error("y")}) == Error("x")


def test_and_then():
    assert Ok(1).and_then(lambda x: Ok(x + 1)) == Ok(2)
    assert Ok(1).and_then(lambda x: Error("x")) == Error("x")
    assert Error("e").and_then(lambda x: Ok(x + 1)) == Error("e")


def test_sequence():
    assert sequence([Ok(1), Ok(2)]) == Ok([1, 2])
    assert sequence([Ok(1), Error("x"), Error("y")]) == Error("x")
    assert sequence([]) == Ok([])


def test_map():
    assert Ok(1).map(lambda x: x + 1) == Ok(2)
    assert Error("x").map(lambda x: x + 1) == Error("x")


def test_map_error():
    assert Error("x").map_error(str.upper) == Error("X")
    assert Ok(1).map_error(str.upper) == Ok(1)
