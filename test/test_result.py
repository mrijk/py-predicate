from predicate.result import Error, Ok, collect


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
