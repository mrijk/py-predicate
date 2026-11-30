from predicate import has_docstring_p, uses_global_p

COUNTER = 0


def reads():
    return COUNTER + 1


def writes():
    global COUNTER
    COUNTER = 1


def nested():
    return lambda: COUNTER


def builtin():
    return len([])


def local(x):
    return x


def documented():
    """Doc."""


def blank_doc():
    pass


blank_doc.__doc__ = "  "


def test_uses_global():
    assert uses_global_p("COUNTER")(reads)
    assert uses_global_p("COUNTER")(writes)
    assert uses_global_p("COUNTER")(nested)
    assert uses_global_p("len")(builtin)
    assert not uses_global_p("COUNTER")(local)


def test_uses_global_no_code():
    assert not uses_global_p("len")(len)
    assert not uses_global_p("len")(42)


def test_has_docstring():
    assert has_docstring_p(documented)
    assert not has_docstring_p(blank_doc)
    assert not has_docstring_p(local)
    assert not has_docstring_p(None)
