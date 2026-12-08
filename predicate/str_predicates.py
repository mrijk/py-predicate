import random
import re
import string
from base64 import b64decode, b64encode
from collections.abc import Callable, Iterable, Iterator
from collections.abc import Set as AbstractSet
from datetime import date, datetime, time
from typing import Any
from urllib.parse import urlsplit

from predicate import fn_p
from predicate.predicate import Predicate


def create_is_str_p(fn: Callable[..., Any], alphabet: str | None = None) -> Predicate[str]:
    """Return a predicate for a str method such as str.isdigit; with an alphabet, it generates strings from it."""
    if alphabet is None:
        return fn_p(fn=fn)
    return fn_p(fn=fn, generate_true_fn=lambda: _random_strings_from(alphabet))


def _random_strings_from(alphabet: str) -> Iterator[str]:
    # ponytail: ASCII only, though e.g. str.isdigit also accepts digits from other scripts
    while True:
        yield "".join(random.choices(alphabet, k=random.randint(1, 10)))


is_alnum_p = create_is_str_p(str.isalnum, string.ascii_letters + string.digits)
"""Return True if all characters in the string are alphanumeric and there is at least one character, False otherwise."""

is_alpha_p = create_is_str_p(str.isalpha, string.ascii_letters)
"""Return True if all characters in the string are alphabetic and there is at least one character, False otherwise."""

is_ascii_p = create_is_str_p(str.isascii, string.printable)
"""Return True if the string is empty or all characters in the string are ASCII, False otherwise."""

is_decimal_p = create_is_str_p(str.isdecimal, string.digits)
"""Return True if all characters in the string are decimal characters and there is at least one character, False otherwise."""

is_digit_p = create_is_str_p(str.isdigit, string.digits)
"""Return True if all characters in the string are digits and there is at least one character, False otherwise."""

is_identifier_p = create_is_str_p(str.isidentifier)
"""Return True if the string is a valid identifier according to the language definition, False otherwise."""

is_lower_p = create_is_str_p(str.islower, string.ascii_lowercase)
"""Return True if all cased characters in the string are lowercase and there is at least one cased character, False otherwise."""

is_numeric_p = create_is_str_p(str.isnumeric, string.digits)
"""Return True if all characters in the string are numeric characters, and there is at least one character, False otherwise."""

is_printable_p = create_is_str_p(str.isprintable, string.printable.strip())
"""Return True if all characters in the string are printable or the string is empty, False otherwise."""

is_space_p = create_is_str_p(str.isspace, string.whitespace)
"""Return True if there are only whitespace characters in the string and there is at least one character, False otherwise."""

is_title_p = create_is_str_p(str.istitle)
"""Return True if the string is a titlecased string and there is at least one character, False otherwise."""

is_upper_p = create_is_str_p(str.isupper, string.ascii_uppercase)
"""Return True if all cased characters in the string are uppercase and there is at least one cased character, False otherwise."""


def starts_with_p(prefix: str) -> Predicate[str]:
    """Return True if the string starts with the specified prefix, False otherwise."""
    return fn_p(fn=lambda x: x.startswith(prefix))


def ends_with_p(suffix: str) -> Predicate[str]:
    """Return True if the string ends with the specified suffix, False otherwise."""
    return fn_p(fn=lambda x: x.endswith(suffix))


def _word() -> str:
    return "".join(random.choices(string.ascii_lowercase, k=random.randint(1, 5)))


def _words(sep: str) -> str:
    return sep.join(_word() for _ in range(random.randint(1, 3)))


def _camel() -> str:
    return _word() + "".join(_word().capitalize() for _ in range(random.randint(0, 2)))


def _forever(make: Callable[[], str]) -> Callable[[], Iterator[str]]:
    return lambda: iter(make, None)


def _str_p(fn: Callable[[str], bool], true: Callable[[], str], false: Callable[[], str]) -> Predicate[str]:
    return fn_p(fn=fn, generate_true_fn=_forever(true), generate_false_fn=_forever(false))


def _is_int_str(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        int(value)
    except ValueError:
        return False
    return True


is_int_str_p = _str_p(_is_int_str, lambda: str(random.randint(-1000, 1000)), _word)
"""Return True for strings (including subclasses) accepted by int(value), using its default base and runtime limits."""


def _matches(pattern: str) -> Callable[[str], bool]:
    regex = re.compile(pattern)
    return lambda x: regex.fullmatch(x) is not None


is_stripped_p = _str_p(
    lambda x: x == x.strip(), _word, lambda: random.choice([" ", "\t", "\n"]) + _word() + random.choice([" ", "\n"])
)
"""Return True if the string has no leading or trailing whitespace, False otherwise."""

is_blank_p = _str_p(lambda x: not x.strip(), lambda: random.choice(string.whitespace) * random.randint(0, 5), _word)
"""Return True if the string is empty or only contains whitespace, False otherwise."""

is_single_line_p = _str_p(lambda x: "\n" not in x, _word, lambda: _word() + "\n" + _word())
"""Return True if the string contains no newline, False otherwise."""

is_capitalized_p = _str_p(lambda x: x[:1].isupper() and x[1:] == x[1:].lower(), lambda: _word().capitalize(), _word)
"""Return True if the first character is uppercase and the rest is lowercase, False otherwise."""

# ponytail: ASCII only, no leading/trailing/double separators; loosen the patterns if that turns out too strict
is_snake_case_p = _str_p(_matches(r"[a-z0-9]+(_[a-z0-9]+)*"), lambda: _words("_"), lambda: _words("_").upper())
"""Return True if the string is snake_case, False otherwise."""

is_kebab_case_p = _str_p(_matches(r"[a-z0-9]+(-[a-z0-9]+)*"), lambda: _words("-"), lambda: _words("-").upper())
"""Return True if the string is kebab-case, False otherwise."""

is_camel_case_p = _str_p(_matches(r"[a-z][a-zA-Z0-9]*"), _camel, lambda: _camel().capitalize())
"""Return True if the string is camelCase (starts lowercase, no separators), False otherwise."""


def _parses(parse: Callable[[str], object]) -> Callable[[Any], bool]:
    def check(value: Any) -> bool:
        if not isinstance(value, str):
            return False
        try:
            parse(value)
        except ValueError:
            return False
        return True

    return check


def _hex(length: int) -> str:
    return "".join(random.choices("0123456789abcdef", k=length))


def _bad() -> str:
    return _word() + "!"


# ponytail: loose on purpose (one "@", a dot in the domain, no whitespace); strict RFC 5322 is not practical
is_email_p = _str_p(_matches(r"[^@\s]+@[^@\s]+\.[^@\s]+"), lambda: f"{_word()}@{_word()}.{_word()}", _word)
"""Return True if the string looks like an email address (local@domain.tld), False otherwise."""


def _url_schemes(schemes: Iterable[str] | None) -> set[str] | None:
    if schemes is None:
        return None
    allowed = {schemes} if isinstance(schemes, str) else set(schemes)
    if not allowed:
        raise ValueError("schemes must not be empty")
    return {s.lower() for s in allowed}


def _is_url(value: object, allowed: AbstractSet[str] | None) -> bool:
    if not isinstance(value, str) or re.search(r"\s", value):
        return False
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    return bool(parts.scheme and parts.netloc) and (allowed is None or parts.scheme in allowed)


def is_url_p(schemes: Iterable[str] | None = None) -> Predicate[str]:
    """Return True if the string is a URL with a scheme and a network location, optionally limited to schemes."""
    allowed = _url_schemes(schemes)
    make = lambda: f"{random.choice(sorted(allowed or ['http']))}://{_word()}.{_word()}/{_word()}"  # noqa: E731
    return _str_p(lambda x: _is_url(x, allowed), make, _word)


is_hex_p = _str_p(_matches(r"[0-9a-fA-F]+"), lambda: _hex(random.randint(1, 16)), _bad)
"""Return True if the string consists of one or more hexadecimal digits (no 0x prefix), False otherwise."""

is_base64_p = _str_p(
    _parses(lambda x: b64decode(x, validate=True)),
    lambda: b64encode(random.randbytes(random.randint(0, 12))).decode(),
    _bad,
)
"""Return True if the string is valid, padded standard base64 (the empty string included), False otherwise."""


def _random_date() -> date:
    return date.fromordinal(random.randint(1, date.max.toordinal()))


# ponytail: accepts whatever date.fromisoformat does on this Python (3.11+ also allows 20240131 and week dates)
is_iso_date_p = _str_p(_parses(date.fromisoformat), lambda: _random_date().isoformat(), _bad)
"""Return True if the string is accepted by date.fromisoformat, False otherwise."""

# ponytail: like datetime.fromisoformat, a date-only string such as "2024-01-31" is accepted
is_iso_datetime_p = _str_p(
    _parses(datetime.fromisoformat),
    lambda: datetime.combine(_random_date(), time(random.randint(0, 23), random.randint(0, 59))).isoformat(),
    _bad,
)
"""Return True if the string is accepted by datetime.fromisoformat, False otherwise."""

_SEMVER = (
    r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(-((0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(\.(0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(\+([0-9a-zA-Z-]+(\.[0-9a-zA-Z-]+)*))?"
)

is_semver_p = _str_p(
    _matches(_SEMVER),
    lambda: ".".join(str(random.randint(0, 20)) for _ in range(3)) + random.choice(["", "-rc.1", "+build5"]),
    lambda: f"{random.randint(0, 9)}.{random.randint(0, 9)}",
)
"""Return True if the string is a semantic version as defined by semver.org (no leading "v"), False otherwise."""

is_slug_p = _str_p(_matches(r"[a-z0-9]+(-[a-z0-9]+)*"), lambda: _words("-"), lambda: _words("-").upper())
"""Return True if the string is a lowercase ASCII URL slug (words joined by single hyphens), False otherwise."""

_LABEL = r"[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
_is_hostname_syntax = _matches(rf"{_LABEL}(\.{_LABEL})*")

is_hostname_p = _str_p(
    lambda x: len(x) <= 253 and _is_hostname_syntax(x),
    lambda: ".".join(_word() for _ in range(random.randint(1, 3))),
    lambda: f"{_word()}_{_word()}",
)
"""Return True if the string is a valid RFC 1123 hostname (no trailing dot, at most 253 characters), False otherwise."""


def _mac() -> str:
    return random.choice([":", "-"]).join(_hex(2) for _ in range(6))


# ponytail: colon or hyphen separated only (one separator throughout); no Cisco "aabb.ccdd.eeff" form
is_mac_address_p = _str_p(_matches(r"[0-9a-fA-F]{2}([:-])([0-9a-fA-F]{2}\1){4}[0-9a-fA-F]{2}"), _mac, _bad)
"""Return True if the string is a MAC address of six hex pairs separated by ':' or '-', False otherwise."""

is_float_str_p = _str_p(_parses(float), lambda: str(random.uniform(-1000, 1000)), _bad)
"""Return True for strings accepted by float(value), which includes "1e3", "nan" and "inf", False otherwise."""


def _encodable(codec: str, extra: str, bad: Callable[[], str]) -> Predicate[str]:
    # UnicodeEncodeError is a ValueError, so _parses already treats it as "no"
    return _str_p(_parses(lambda x: x.encode(codec)), lambda: _word() + random.choice(extra), lambda: _word() + bad())


is_utf8_encodable_p = _encodable("utf-8", "éß€漢😀", lambda: chr(random.randint(0xD800, 0xDFFF)))
"""Return True if the string can be encoded as UTF-8 (it has no lone surrogates), False otherwise."""

is_latin1_p = _encodable("latin-1", "éß£", lambda: random.choice("€漢😀"))
"""Return True if the string can be encoded as Latin-1 (all code points up to U+00FF), False otherwise."""
