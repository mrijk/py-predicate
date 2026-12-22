import pytest
from generator.generate_false.helpers import assert_generated_false
from generator.generate_true.helpers import assert_generated_true

from predicate import (
    is_base64_p,
    is_email_p,
    is_float_str_p,
    is_hex_p,
    is_hostname_p,
    is_iso_date_p,
    is_iso_datetime_p,
    is_latin1_p,
    is_mac_address_p,
    is_semver_p,
    is_slug_p,
    is_url_p,
    is_utf8_encodable_p,
)

CASES = [
    (is_email_p, ["a@b.co", "first.last+tag@example.org"], ["", "a@b", "a b@c.d", "@b.c", "a@@b.c"]),
    (is_url_p(), ["http://example.com", "ftp://host/x?y=1#z"], ["example.com", "http://", "http://a b", "http://[x"]),
    (is_hex_p, ["0", "deadBEEF"], ["", "0x1f", "xyz"]),
    (is_base64_p, ["", "aGk=", "AAAA"], ["aGk", "a!b=", "é"]),
    (is_iso_date_p, ["2024-01-31", "2024-02-29"], ["2023-02-29", "31-01-2024", "", "2024-13-01"]),
    (is_iso_datetime_p, ["2024-01-31T10:20:30", "2024-01-31T10:20:30+01:00"], ["2024-01-31T25:00", "nope"]),
    (is_semver_p, ["1.2.3", "0.0.0-rc.1+build.5"], ["1.2", "v1.2.3", "01.2.3", "1.2.3-"]),
    (is_slug_p, ["a", "hello-world-2"], ["", "Hello", "a--b", "-a", "a_b"]),
    (
        is_hostname_p,
        ["localhost", "a-b.example.com"],
        ["", "-a.com", "a_b.com", "a..b", "a" * 64, ".".join(["abc"] * 70)],
    ),
    (
        is_mac_address_p,
        ["aa:bb:cc:dd:ee:ff", "AA-BB-CC-DD-EE-FF"],
        ["aa:bb-cc:dd:ee:ff", "aa:bb:cc:dd:ee", "gg:bb:cc:dd:ee:ff"],
    ),
    (is_float_str_p, ["1.5", "-5", "1e3", " 2 "], ["", "abc", "1,5"]),
    (is_utf8_encodable_p, ["", "café", "😀"], ["a\ud800", "\udfff"]),
    (is_latin1_p, ["", "café", "£"], ["€", "漢", "😀"]),
]


@pytest.mark.parametrize("predicate, value", [(p, v) for p, good, _ in CASES for v in good], ids=lambda x: repr(x)[:30])
def test_accepts(predicate, value):
    assert predicate(value)


@pytest.mark.parametrize("predicate, value", [(p, v) for p, _, bad in CASES for v in bad], ids=lambda x: repr(x)[:30])
def test_rejects(predicate, value):
    assert not predicate(value)


@pytest.mark.parametrize("predicate", [p for p, _, _ in CASES], ids=lambda x: repr(x)[:30])
def test_generate(predicate):
    assert_generated_true(predicate)
    assert_generated_false(predicate)


@pytest.mark.parametrize(
    "predicate", [is_base64_p, is_iso_date_p, is_float_str_p, is_url_p(), is_utf8_encodable_p, is_latin1_p]
)
def test_rejects_non_strings(predicate):
    assert not predicate(5)
    assert not predicate(b"aGk=")


def test_is_url_p_schemes():
    predicate = is_url_p(["https", "WSS"])
    assert predicate("https://a.b")
    assert predicate("wss://a.b")
    assert not predicate("http://a.b")
    assert_generated_true(predicate)
    assert is_url_p("ftp")("ftp://a.b")
    with pytest.raises(ValueError, match="schemes must not be empty"):
        is_url_p([])
