from predicate import (
    arity_ge_p,
    arity_le_p,
    arity_p,
    has_annotations_p,
    has_param_p,
    is_keyword_only_p,
    is_variadic_p,
    returns_type_p,
)


def plain(a, b):
    pass


def variadic(*args, **kwargs):
    pass


def kw_only(a, *, b):
    pass


def annotated(a: int) -> str:
    return ""


def return_only() -> int:
    return 1


def test_arity():
    assert arity_p(2)(plain)
    assert not arity_p(1)(plain)
    assert arity_ge_p(2)(plain)
    assert not arity_ge_p(3)(plain)
    assert arity_le_p(2)(plain)
    assert not arity_le_p(1)(plain)


def test_has_param():
    assert has_param_p("a")(plain)
    assert not has_param_p("z")(plain)


def test_variadic():
    assert is_variadic_p(variadic)
    assert not is_variadic_p(plain)


def test_keyword_only():
    assert is_keyword_only_p(kw_only)
    assert not is_keyword_only_p(plain)


def test_has_annotations():
    assert has_annotations_p(annotated)
    assert has_annotations_p(return_only)
    assert not has_annotations_p(plain)


def test_returns_type():
    assert returns_type_p(str)(annotated)
    assert not returns_type_p(int)(annotated)
    assert not returns_type_p(int)(plain)


def test_no_signature():
    assert not arity_p(0)(42)
    assert not is_variadic_p(42)
