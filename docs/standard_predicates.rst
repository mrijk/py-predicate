Standard predicates
===================

This section describes the predicates that are included in py-predicate.

.. include:: set_predicates.rst
.. include:: str_predicates.rst

all_p
-----

This predicate tests if for all elements in an Iterable, the enclosed predicate is True:

.. code-block:: python

    from predicate import all_p, is_int_p

    # Predicate to test if all items in an iterable are of type int
    all_int = all_p(is_int_p)

    assert all_int([1, 2, 3])
    assert not all_int([None, 2, 3])

The equivalent code without using predicates could be something like:

.. code-block:: python

    def all_int(iter: Iterable) -> bool:
        return all(isinstance(ele, int) for ele in iter)


unique_p and unique_by_p
------------------------

``unique_p`` checks that the elements of an iterable are distinct. Use
``unique_by_p(key)`` to compare the results of applying a key function:

.. code-block:: python

    from predicate import unique_by_p, unique_p

    assert unique_p([1, 2, 3])
    assert not unique_p([1, 2, 1])
    assert not unique_by_p(str.casefold)(["Alice", "ALICE"])

Duplicate keys and unhashable values or keys make the predicate false.
Exceptions raised by the key function propagate to the caller.
``explain`` traverses the iterable once and reports the duplicate key and both
indices, or the unhashable key and its index.

Both forms support JSON, YAML and DOT output. ``unique_p`` round-trips through
``from_json``. The keyed form's output includes a display name for the callable
and cannot reconstruct it. LaTeX output is unsupported for both forms.
Uniqueness is an atomic predicate. Containment tests predicate equality and
the optimizer leaves the predicate unchanged.


all_values_p
------------

This predicate tests if every value of a mapping satisfies a predicate. It is ``values_p(all_p(predicate))``.

.. code-block:: python

    from predicate import all_values_p, is_int_p

    assert all_values_p(is_int_p)({"a": 1, "b": 2})
    assert not all_values_p(is_int_p)({"a": 1, "b": "x"})

always_false_p
--------------

This predicate ignores any arguments and always returns False:

.. code-block:: python

    from predicate import always_false_p

    assert not always_false_p(13)


This might be the result of an optimization.

always_p
--------

Synonym for always_true_p.


always_true_p
-------------

This predicate ignores any arguments and always returns True:

.. code-block:: python

    from predicate import always_true_p

    assert always_true_p(13)


This might be the result of an optimization.

any_p
-----

This predicate tests if for any element in an Iterable, the enclosed predicate is True:

.. code-block:: python

    from predicate import any_p, is_int_p

    # Predicate to test if any of the items in an iterable is of type int
    any_int = any_p(is_int_p)

    assert not any_int(())
    assert any_int((1, 2, 3))
    assert any_int([1, 2, 3])
    assert any_int([None, 2, 3])


comp_p
------

This predicate transforms the input with a function and then tests the result against a predicate.

.. code-block:: python

    from predicate import comp_p, ge_p

    # True if the length of the list is >= 3
    long_enough = comp_p(len, ge_p(3))

    assert long_enough([1, 2, 3])
    assert not long_enough([1, 2])

count_p
-------

The count_p accepts two paramters. The ``predicate`` is evaluated and adds 1 to the count if True,
otherwise 0. The ``length_p`` evaluates the final count and is returned as the value of the
count_p itself.

In the next example we define a predicate that returns True if the number of elements in the
iterable that are greater or equal 1, is exactly 1.

.. code-block:: python

    from predicate import count_p, ge_p, eq_p

    predicate = count_p(predicate=ge_p(1), length_p=eq_p(1))

    assert predicate([1])
    assert not predicate([1, 3])

For the common cases ``exactly_zero_p`` and ``exactly_one_p`` are shortcuts for ``count_p`` with
``length_p=eq_p(0)`` and ``length_p=eq_p(1)``:

.. code-block:: python

    from predicate import exactly_one_p, exactly_zero_p, ge_p

    assert exactly_zero_p(ge_p(1))([0, -1])
    assert exactly_one_p(ge_p(1))([0, 1])
    assert not exactly_one_p(ge_p(1))([1, 1])


eq_false_p
----------

This predicates tests if the argument is False.

.. code-block:: python

    from predicate import eq_false_p

    assert eq_false_p(False)
    assert not eq_false_p(True)

Note that this tests for the exact boolean value False. If you want to test for falsy values, see:
:ref:`is_falsy_p`.

eq_p
----

This predicates tests for equality.

.. code-block:: python

    from predicate import eq_p

    eq_2 = eq_p(2)

    assert eq_2(2)
    assert not eq_2(3)

eq_true_p
----------

This predicates tests if the argument is True.

.. code-block:: python

    from predicate import eq_true_p

    assert not eq_true_p(False)
    assert eq_true_p(True)

Note that this tests for the exact boolean value True. If you want to test for falsy values, see:
:ref:`is_truthy_p`.

fn_p
----

This predicate can be used to wrap any (lambda) function:

.. code-block:: python

    from predicate import fn_p

    square_ge_2 = fn_p(lambda x: x * x >= 2)

    assert not square_ge_2(1)
    assert square_ge_2(2)

Both synchronous and async callables are supported.

.. code-block:: python

    from predicate import fn_p

    async def is_positive(x: int) -> bool:
        return x > 0

    assert fn_p(is_positive)(5)
    assert not fn_p(is_positive)(-1)

ge_le_p
-------

This predicate tests if a value satisfies ``lower <= x <= upper``.

.. code-block:: python

    from predicate import ge_le_p

    between_2_and_5 = ge_le_p(2, 5)

    assert between_2_and_5(2)
    assert between_2_and_5(5)
    assert not between_2_and_5(1)
    assert not between_2_and_5(6)

ge_lt_p
-------

This predicate tests if a value satisfies ``lower <= x < upper``.

.. code-block:: python

    from predicate import ge_lt_p

    predicate = ge_lt_p(2, 5)

    assert predicate(2)
    assert predicate(4)
    assert not predicate(5)

ge_p
----

This predicates tests for greater or equal a value.

.. code-block:: python

    from predicate import ge_p

    ge_2 = ge_p(2)

    assert ge_2(2)
    assert not ge_2(1)

gt_le_p
-------

This predicate tests if a value satisfies ``lower < x <= upper``.

.. code-block:: python

    from predicate import gt_le_p

    predicate = gt_le_p(2, 5)

    assert predicate(3)
    assert predicate(5)
    assert not predicate(2)

gt_lt_p
-------

This predicate tests if a value satisfies ``lower < x < upper``.

.. code-block:: python

    from predicate import gt_lt_p

    predicate = gt_lt_p(2, 5)

    assert predicate(3)
    assert not predicate(2)
    assert not predicate(5)

gt_p
----

This predicates tests for greater than a value.

.. code-block:: python

    from predicate import gt_p

    gt_2 = gt_p(2)

    assert not gt_2(2)
    assert gt_2(3)

has_any_key_p
-------------

This predicate tests if a mapping contains at least one of the given keys. It is ``keys_p(intersects_p(set(keys)))``.

.. code-block:: python

    from predicate import has_any_key_p

    assert has_any_key_p("a", "b")({"a": 1})
    assert not has_any_key_p("a", "b")({"c": 1})

has_item_p
----------

This predicate tests if a mapping contains a key and the value of that key satisfies a predicate. It is ``has_path_p(eq_p(key), predicate)``.

.. code-block:: python

    from predicate import has_item_p, is_int_p

    assert has_item_p("a", is_int_p)({"a": 1})
    assert not has_item_p("a", is_int_p)({"a": "x"})
    assert not has_item_p("a", is_int_p)({"b": 1})

has_items_p
-----------

This predicate tests if a mapping contains all key-value pairs of another mapping. The values must be hashable. It is ``items_p(is_superset_p(set(mapping.items())))``.

.. code-block:: python

    from predicate import has_items_p

    assert has_items_p({"a": 1})({"a": 1, "b": 2})
    assert not has_items_p({"a": 1})({"a": 2})

has_key_p
---------

This predicate tests if a mapping contains at least one key satisfying a predicate.
See :doc:`has_key_p` for full documentation and examples.

.. code-block:: python

    from predicate import eq_p, has_key_p

    has_name = has_key_p(eq_p("name"))

    assert has_name({"name": "Alice"})
    assert not has_name({"age": 30})

has_keys_p
----------

This predicate tests if a mapping contains all of the given keys, and possibly more. It is ``keys_p(is_superset_p(set(keys)))``.

.. code-block:: python

    from predicate import has_keys_p

    assert has_keys_p("a", "b")({"a": 1, "b": 2, "c": 3})
    assert not has_keys_p("a", "b")({"a": 1})

has_length_p
------------

This predicate tests the length of an iterable against another predicate.

.. code-block:: python

    from predicate import has_length_p, lt_p

    has_length_lt_2 = has_length_p(lt_p(2))

    assert not has_length_lt_2([1, 2, 3])
    assert has_length_lt_2({1})


has_path_p
----------

This predicate tests if a nested mapping contains a path where each step's key satisfies the corresponding predicate.

.. code-block:: python

    from predicate import eq_p, has_path_p

    # True if the dict has key "user" whose value has key "name"
    has_user_name = has_path_p(eq_p("user"), eq_p("name"))

    assert has_user_name({"user": {"name": "Alice"}})
    assert not has_user_name({"user": {"age": 30}})
    assert not has_user_name({"name": "Alice"})

has_unique_values_p
-------------------

This predicate tests if a mapping has no duplicate values. It is ``values_p(unique_p)``, so the values must be hashable.

.. code-block:: python

    from predicate import has_unique_values_p

    assert has_unique_values_p()({"a": 1, "b": 2})
    assert not has_unique_values_p()({"a": 1, "b": 1})

has_value_p
-----------

This predicate tests if at least one value of a mapping satisfies a predicate. It is ``values_p(any_p(predicate))``.

.. code-block:: python

    from predicate import has_value_p, is_int_p

    assert has_value_p(is_int_p)({"a": "x", "b": 1})
    assert not has_value_p(is_int_p)({"a": "x"})

implements_protocol_p
---------------------

This predicate tests if a class implements a ``runtime_checkable`` protocol. The class is instantiated
without arguments for the check. With ``args_match=True`` the method signatures (parameter names,
annotations and return type) must also match exactly.

.. code-block:: python

    from typing import Protocol, runtime_checkable
    from predicate import implements_protocol_p

    @runtime_checkable
    class SupportsClose(Protocol):
        def close(self) -> None: ...

    class File:
        def close(self) -> None:
            pass

    class Door:
        def close(self, force: bool) -> None:
            pass

    assert implements_protocol_p(SupportsClose)(File)
    assert implements_protocol_p(SupportsClose)(Door)
    assert not implements_protocol_p(SupportsClose, args_match=True)(Door)

implies_p
---------

This predicate tests if one predicate implies another one.

.. code-block:: python

    from predicate import implies_p, ge_p

    p = ge_p(2)
    q = ge_p(3)

    assert not implies_p(q)(p)  # p does not imply q
    assert implies_p(p)(q)  # q implies p


is_bool_p
---------

This predicate tests if the value is of type ``bool``. Only True if the value is either ``False`` or ``True``.

.. code-block:: python

    from predicate import is_bool_p

    assert is_bool_p(False)
    assert is_bool_p(True)


is_bytes_p
----------

This predicate tests if the value is of type ``bytes``.

.. code-block:: python

    from predicate import is_bytes_p

    assert not is_bytes_p("hello")
    assert not is_bytes_p(bytearray(b"hello"))
    assert is_bytes_p(b"hello")
    assert is_bytes_p(b"")

is_callable_p
-------------

This predicate tests if the value is of type ``Callable``.

.. code-block:: python

    from predicate import is_callable_p

    assert is_callable(is_callable)
    assert is_callable(lambda x: x)
    assert is_callable(str.upper)



is_close_p
----------

This predicate tests if a float value is approximately equal to a target, accounting for
floating-point rounding errors. It wraps :func:`math.isclose` with configurable ``rel_tol``
and ``abs_tol`` parameters.

.. code-block:: python

    from predicate import is_close_p

    predicate = is_close_p(1.0)

    assert predicate(1.0)
    assert predicate(1.0 + 1e-10)   # within default relative tolerance
    assert not predicate(1.1)

Use ``abs_tol`` when comparing values near zero:

.. code-block:: python

    from predicate import is_close_p

    near_zero = is_close_p(0.0, abs_tol=1e-6)

    assert near_zero(1e-7)
    assert not near_zero(1e-5)

is_complex_p
------------

This predicate tests if the value is of type ``complex``.

.. code-block:: python

    from predicate import is_complex_p

    assert not is_complex(1)
    assert is_complex(complex(1, 1))
    assert is_complex(1 + 1j)

is_container_p
--------------

This predicate tests if the value is of type ``Container``.

.. code-block:: python

    from predicate import is_container_p

    assert is_container_p((1, 2, 3))
    assert is_container_p([1, 2, 3])
    assert is_container_p({1, 2, 3})
    assert is_container_p({"one": 1, "two": 2, "three": 3})
    assert is_container_p("one")  # a string is also a container!


is_counter_p
------------

This predicate tests if the value is a ``collections.Counter``.

.. code-block:: python

    from collections import Counter
    from predicate import is_counter_p

    assert is_counter_p(Counter("aab"))
    assert not is_counter_p({"a": 2})

is_date_p
---------

This predicate tests if the value is of type ``date``.

Note that ``datetime`` is a subclass of ``date``, so ``datetime`` values also match.
If you need to distinguish, combine with ``~is_datetime_p``.

.. code-block:: python

    from datetime import date, datetime
    from predicate import is_date_p

    assert is_date_p(date.today())
    assert is_date_p(datetime.now())  # datetime is a subclass of date
    assert not is_date_p("2024-01-01")

is_datetime_p
-------------

This predicate tests if the value is of type ``datetime``.

.. code-block:: python

    from datetime import datetime
    from predicate import is_datetime_p

    assert is_datetime_p(datetime.now())

is_defaultdict_p
----------------

This predicate tests if the value is a ``collections.defaultdict``.

.. code-block:: python

    from collections import defaultdict
    from predicate import is_defaultdict_p

    assert is_defaultdict_p(defaultdict(int))
    assert not is_defaultdict_p({})

is_dict_p
---------

This predicate tests if the value is of type ``dict``.

.. code-block:: python

    from predicate import is_dict_p

    assert is_dict_p({"one": 1, "two": 2, "three": 3})



is_dict_of_p
------------

This predicate tests if the value is of type ``dict`` and the key and values match the predicates.

.. code-block:: python

    from predicate import is_dict_of_p, is_int_p, eq_p

    # test for dictionaries that have keys x and y. The values should be integers
    predicate = is_dict_of_p((eq_p("x"), is_int_p), (eq_p("y"), is_int_p))

    assert predicate({"x": 1, "y": 7})


is_empty_p
----------

This predicate tests if an iterable is empty.

.. code-block:: python

    from predicate import is_empty_p

    assert is_empty_p(())
    assert is_empty_p({})
    assert is_empty_p([])
    assert is_empty_p("")

divisible_by_p
--------------

This predicate tests if an integer is divisible by n. ``multiple_of_p`` is an alias.

.. code-block:: python

    from predicate import divisible_by_p

    assert divisible_by_p(3)(9)
    assert not divisible_by_p(3)(4)

coprime_with_p
--------------

This predicate tests if an integer has no common divisor with n other than 1.

.. code-block:: python

    from predicate import coprime_with_p

    assert coprime_with_p(9)(4)
    assert not coprime_with_p(9)(6)

is_factor_of_p
--------------

This predicate tests if an integer is a (nonzero) factor of n.

.. code-block:: python

    from predicate import is_factor_of_p

    assert is_factor_of_p(12)(3)
    assert not is_factor_of_p(12)(5)

is_byte_p
---------

This predicate tests if an integer is in the range 0..255. ``is_uint8_p`` is an alias.
``is_int32_p`` and ``is_int64_p`` do the same for signed 32-bit and 64-bit integers.

.. code-block:: python

    from predicate import is_byte_p, is_int32_p

    assert is_byte_p(255)
    assert not is_byte_p(256)
    assert is_int32_p(-(2**31))
    assert not is_int32_p(2**31)

has_bit_set_p
-------------

This predicate tests if bit i of an integer is set, where bit 0 is the least significant.
``has_all_bits_p(mask)`` tests if all bits of the mask are set.

.. code-block:: python

    from predicate import has_all_bits_p, has_bit_set_p

    assert has_bit_set_p(2)(0b100)
    assert not has_bit_set_p(1)(0b100)
    assert has_all_bits_p(0b101)(0b111)
    assert not has_all_bits_p(0b101)(0b100)

popcount_p
----------

This predicate applies a predicate to the number of set bits of an integer.
``bit_length_p`` does the same for the bit length (``int.bit_length``).

.. code-block:: python

    from predicate import bit_length_p, eq_p, le_p, popcount_p

    assert popcount_p(eq_p(1))(8)
    assert not popcount_p(eq_p(1))(7)
    assert bit_length_p(le_p(8))(255)
    assert not bit_length_p(le_p(8))(256)

is_even_p
---------

This predicate tests if an integer is even.

.. code-block:: python

    from predicate import is_even_p

    assert is_even_p(0)
    assert is_even_p(4)
    assert not is_even_p(3)

.. _is_falsy_p:

is_falsy_p
----------

This predicate tests for falsy values, for example False, "", {}, [], 0, etc.

.. code-block:: python

    from predicate import is_falsy_p

    assert is_falsy_p(0)
    assert is_falsy_p({})

is_finite_p
-----------

This predicate tests if the value is a finite number (i.e. not infinite and not NaN).

.. code-block:: python

    import math
    from predicate import is_finite_p

    assert not is_finite_p(math.inf)
    assert not is_finite_p(math.nan)
    assert is_finite_p(42)

is_float_p
----------

This predicate tests if the value is of type ``float``.

.. code-block:: python

    from predicate import is_float_p

    assert not is_float_p(3)
    assert is_float_p(3.14)


is_frozendict_of_p
------------------

This predicate tests if the value is of type ``frozendict`` (Python 3.15+) and the keys and values match the predicates,
like ``is_dict_of_p``. On older Python versions it always returns ``False``.

.. code-block:: python

    from predicate import is_frozendict_of_p, is_int_p

    predicate = is_frozendict_of_p(("x", is_int_p), ("y", is_int_p))

    assert predicate(frozendict({"x": 1, "y": 7}))
    assert not predicate({"x": 1, "y": 7})  # a dict, not a frozendict

is_frozendict_p
---------------

This predicate tests if the value is of type ``frozendict`` (Python 3.15+). On older Python versions it always returns ``False``.

.. code-block:: python

    from predicate import is_frozendict_p

    assert not is_frozendict_p({"one": 1})  # a dict, not a frozendict
    assert is_frozendict_p(frozendict({"one": 1}))
    assert is_frozendict_p(frozendict())

is_frozenset_of_p
-----------------

This predicate tests if the value is a frozenset, where all items in the frozenset conform to
a given predicate.

.. code-block:: python

    from predicate import is_frozenset_of_p, is_str_p

    is_frozenset_of_str = is_frozenset_of_p(is_str_p)

    assert not is_frozenset_of_str(frozenset({"one", "two", 3}))
    assert not is_frozenset_of_str({"foo"})  # a set, not a frozenset
    assert is_frozenset_of_str(frozenset({"foo"}))

is_frozenset_p
--------------

This predicate tests if the value is of type ``frozenset``.

.. code-block:: python

    from predicate import is_frozenset_p

    assert not is_frozenset_p({1, 2, 3})  # a set, not a frozenset
    assert is_frozenset_p(frozenset({1, 2, 3}))
    assert is_frozenset_p(frozenset())

is_hashable_p
-------------

This predicate tests if the value is hashable.

.. code-block:: python

    from predicate import is_hashable_p

    assert not is_hashable_p({})
    assert is_hashable_p("foo")

is_inf_p
--------

This predicate tests if the value is infinite.

.. code-block:: python

    import math
    from predicate import is_inf_p

    assert not is_inf_p(3)
    assert is_inf_p(math.inf)

is_instance_p
-------------

This predicate tests if the value is an instance of one or more given classes.

.. code-block:: python

    from predicate import is_instance_p

    is_int_or_str = is_instance_p(int, str)

    assert is_int_or_str(42)
    assert is_int_or_str("hello")
    assert not is_int_or_str(3.14)

is_int_p
--------

This predicate tests if the value is of type ``int``.

.. code-block:: python

    from predicate import is_int_p

    assert not is_int_p(3.14)
    assert is_int_p(3)


is_iterable_of_p
----------------

This predicate tests if the value is an ``Iterable`` and all its elements satisfy the given predicate.

.. code-block:: python

    from predicate import is_iterable_of_p, is_int_p

    all_ints = is_iterable_of_p(is_int_p)

    assert all_ints([1, 2, 3])
    assert all_ints((1,))
    assert not all_ints([1, "two", 3])

is_iterable_p
-------------

This predicate tests if the value is of type ``Iterable``.

.. code-block:: python

    from predicate import is_iterable_p

    assert is_iterable_p([1, 2, 3])
    assert is_iterable_p("hello")
    assert not is_iterable_p(42)

is_list_of_p
------------

This predicate predicate tests if the value if a list, where all items in the list conform to
a given predicate.

.. code-block:: python

    from predicate import is_list_of_p, is_str_p

    is_list_of_str = is_list_of_p(is_str_p)

    assert not is_list_of_str(["one", "two", 3])
    assert is_list_of_str(["foo"])


is_list_p
---------

This predicate tests if the value is of type ``list``.

.. code-block:: python

    from predicate import is_list_p

    assert not is_list_p({1, 2, 3})
    assert is_list_p([1, 2, 3])

is_mapping_p
------------

This predicate tests if the value is a ``Mapping`` (i.e. any dict-like type).

.. code-block:: python

    from collections import OrderedDict
    from predicate import is_mapping_p

    assert is_mapping_p({"key": "value"})
    assert is_mapping_p(OrderedDict())
    assert not is_mapping_p([("key", "value")])

is_module_p
-----------

This predicate tests if the value is a module.

.. code-block:: python

    import math
    from predicate import is_module_p

    assert is_module_p(math)
    assert not is_module_p("math")
    assert not is_module_p(math.sqrt)

is_named_tuple_p
----------------

This predicate tests if the value is a named tuple, created with ``typing.NamedTuple`` or ``collections.namedtuple``.
Plain tuples are rejected.

.. code-block:: python

    from typing import NamedTuple

    from predicate import is_named_tuple_p

    class Point(NamedTuple):
        x: int
        y: int

    assert is_named_tuple_p(Point(1, 2))
    assert not is_named_tuple_p((1, 2))

is_nan_p
--------

This predicate tests if the value is ``NaN`` (not a number).

.. code-block:: python

    import math
    from predicate import is_nan_p

    assert not is_nan_p(1)
    assert is_nan_p(math.nan)



is_none_p
---------

This predicate tests if the value is ``None``.

.. code-block:: python

    from predicate import is_none_p

    assert not is_none_p(13)
    assert is_none_p(None)


is_not_none_p
-------------

This predicate tests if the value is not ``None``.

.. code-block:: python

    from predicate import is_not_none_p

    assert not is_not_none_p(None)
    assert is_not_none_p(13)

is_not_empty_p
--------------

This predicate tests if an iterable is not empty.

.. code-block:: python

    from predicate import is_not_empty_p

    assert is_not_empty_p([1])
    assert is_not_empty_p("hello")
    assert not is_not_empty_p([])
    assert not is_not_empty_p("")

is_number_p
-----------

This predicate tests if the value is a number (``int``, ``float``, or ``complex``).
``bool`` values are excluded, consistent with how ``is_int_p`` works.

.. code-block:: python

    from predicate import is_number_p

    assert is_number_p(42)
    assert is_number_p(3.14)
    assert is_number_p(1 + 2j)
    assert not is_number_p(True)  # bool is excluded
    assert not is_number_p("42")

is_normal_p
-----------

This predicate tests if the value is a normal float: finite, non-zero and not subnormal.

.. code-block:: python

    import math
    from predicate import is_normal_p

    assert is_normal_p(1.0)
    assert not is_normal_p(0.0)
    assert not is_normal_p(5e-324)  # subnormal
    assert not is_normal_p(math.inf)

is_odd_p
--------

This predicate tests if an integer is odd.

.. code-block:: python

    from predicate import is_odd_p

    assert is_odd_p(1)
    assert is_odd_p(7)
    assert not is_odd_p(4)

is_ordered_dict_p
-----------------

This predicate tests if the value is a ``collections.OrderedDict``.

.. code-block:: python

    from collections import OrderedDict
    from predicate import is_ordered_dict_p

    assert is_ordered_dict_p(OrderedDict())
    assert not is_ordered_dict_p({})

is_path_p
---------

This predicate tests if the value is a ``pathlib`` path.
Matches ``Path``, ``PurePosixPath``, ``PureWindowsPath``, and any other ``PurePath`` subclass.

.. code-block:: python

    from pathlib import Path, PurePosixPath
    from predicate import is_path_p

    assert is_path_p(Path("/tmp/file.txt"))
    assert is_path_p(PurePosixPath("/etc/hosts"))
    assert not is_path_p("/tmp/file.txt")  # a plain string is not a path

is_predicate_p
--------------

This predicate tests if the value is of type ``Predicate``.

.. code-block:: python

    from predicate import is_predicate_p, eq_p

    assert is_predicate_p(eq_p(1))
    assert not is_predicate_p(42)

is_protocol_p
-------------

This predicate tests if a type is a ``Protocol``.

.. code-block:: python

    from typing import Protocol
    from predicate import is_protocol_p

    class SupportsClose(Protocol):
        def close(self) -> None: ...

    assert is_protocol_p()(SupportsClose)
    assert not is_protocol_p()(int)

is_recursive_p
--------------

This predicate tests if a function is recursive, using a heuristic on its source code: the function calls itself, by
name, through an alias or, for a method, through its first parameter (``self`` or ``cls``) or its class.

.. code-block:: python

    from predicate import is_recursive_p

    def factorial(n):
        return 1 if n <= 1 else n * factorial(n - 1)

    def add(x, y):
        return x + y

    assert is_recursive_p(factorial)
    assert not is_recursive_p(add)

Only direct recursion counts. Mutually recursive functions, where ``is_even`` calls ``is_odd`` and the other way around,
are not recursive, and neither is a function that only contains a recursive inner function. A decorated function is
checked through the function it wraps. Functions without retrievable source, such as builtins or C extensions, are not
recursive, and recursion on another object (``child.depth()``) is not found.

is_tail_recursive_p
-------------------

This predicate tests if a function is tail recursive: it is recursive (see ``is_recursive_p``) and every call to itself
is a tail call, a call whose result is returned as is.

.. code-block:: python

    from predicate import is_tail_recursive_p

    def factorial(n):
        return 1 if n <= 1 else n * factorial(n - 1)

    def factorial_acc(n, acc=1):
        return acc if n <= 1 else factorial_acc(n - 1, acc * n)

    assert is_tail_recursive_p(factorial_acc)
    assert not is_tail_recursive_p(factorial)

A call is a tail call when it is the value of a ``return``, also in the branches of ``if``, ``for``, ``while`` and
``match``, in the branches of a conditional expression and in the last operand of ``and`` and ``or``. It is not a tail
call when the result is used (``n * f(n - 1)``, an argument, a list), when the call is a statement of its own, inside a
``try`` or ``with``, in a comprehension, lambda or nested function, or when it is awaited or yielded from. A function
with a single call that is not a tail call is not tail recursive.

The check is syntactic, and Python doesn't eliminate tail calls: a tail recursive function can still hit the recursion
limit. The limits of ``is_recursive_p`` apply: mutual recursion and recursion on another object are not found.

is_mutually_recursive_p
-----------------------

This predicate tests if a function is mutually recursive: it calls itself through one or more other functions.

.. code-block:: python

    from predicate import is_mutually_recursive_p

    def is_even(n):
        return True if n == 0 else is_odd(n - 1)

    def is_odd(n):
        return False if n == 0 else is_even(n - 1)

    assert is_mutually_recursive_p(is_even)
    assert not is_mutually_recursive_p(factorial)

Callees are found by name (or ``module.name``). Calls through ``self`` or on other objects are not followed, and direct
recursion alone doesn't count: use ``is_recursive_p`` for that.

arity_p
-------

Signature-based predicates on callables, using ``inspect.signature``. A value without a signature (e.g. ``42``) never
matches.

.. code-block:: python

    from predicate import arity_p, has_param_p, is_variadic_p, returns_type_p

    def f(a, b) -> int: ...

    assert arity_p(2)(f)  # or a predicate, e.g. arity_p(ge_p(2))
    assert has_param_p("a")(f)
    assert not is_variadic_p(f)  # *args or **kwargs
    assert returns_type_p(int)(f)  # return annotation; string annotations are not resolved

``is_keyword_only_p`` and ``has_annotations_p`` complete the set.

is_generator_function_p
-----------------------

Predicates on the kind of a callable, based on ``inspect``: ``is_coroutine_function_p`` (alias of ``is_async_p``),
``is_generator_function_p``, ``is_async_generator_p``, ``is_method_p``, ``is_class_method_p``, ``is_static_method_p``,
``is_builtin_p``, ``is_class_p`` and ``is_decorated_p`` (has ``__wrapped__``).

.. code-block:: python

    from predicate import is_class_method_p, is_generator_function_p

    assert is_generator_function_p(gen)
    assert is_class_method_p(C.create)

``is_static_method_p`` only recognizes the raw ``staticmethod`` object (``C.__dict__["f"]``): ``C.f`` is a plain
function. ``is_method_p`` is True for bound methods, including class methods.

calls_p
-------

This predicate tests if the source of a function calls a function or method with the given name.

.. code-block:: python

    from predicate import calls_p

    def f(x):
        return helper(x)

    assert calls_p("helper")(f)
    assert not calls_p("other")(f)

``name(...)`` and ``obj.name(...)`` both match; nothing is resolved, so it is syntactic. Decorators are not looked at.
Like the other source-based predicates it needs source: builtins and the REPL never match.

uses_global_p
-------------

This predicate tests if a function reads or writes a global (or builtin) name. It looks at the bytecode, including nested
functions, so it needs no source.

.. code-block:: python

    from predicate import uses_global_p

    def f():
        return COUNTER + 1

    assert uses_global_p("COUNTER")(f)
    assert not uses_global_p("OTHER")(f)

Builtins like ``len`` are globals too. ``has_docstring_p`` tests for a non-blank docstring.

is_pure_p
---------

This predicate tests if a function is pure, using a heuristic on its source code. A function is rejected if it
contains ``global`` or ``nonlocal``, calls ``open``, ``print``, ``input``, ``exec``, ``eval``, ``compile`` or
``__import__``, or calls into ``os``, ``sys``, ``random``, ``time``, ``datetime``, ``subprocess``, ``logging``,
``shutil`` or ``socket``.

.. code-block:: python

    import random
    from predicate import is_pure_p

    def add(x, y):
        return x + y

    def noisy(x):
        return x + random.random()

    assert is_pure_p(add)
    assert is_pure_p(lambda x: x + 1)
    assert not is_pure_p(noisy)

Impurity is transitive: a function that calls an impure function is impure too. Calls are resolved through the
function's globals, closure and builtins, and the callees' results are cached. Calls to the standard library are covered
by the lists above and not followed, and calls that can't be resolved (parameters, dynamic attributes) are not
considered impure. Recursion is assumed pure.

The CLI ``python -m predicate.coverage PATH [-o snapshot.json]`` reports the purity of all public functions under a path.
Each impure function in the snapshot has a ``reason`` (with ``file:line``) and a ``category``: ``io``, ``system``
(``os``, ``sys``), ``randomness``, ``time``, ``dynamic-code`` (``exec``, ``eval``, ...), ``global-state`` or ``side-effect``. A function that returns no value, yields nothing and
doesn't raise can only have effects, so it gets the category ``side-effect`` (a validator that raises is pure). Only the
function itself is judged: a function that calls one without a result is not impure for that reason. For a
transitive impurity the category is that of the root cause. ``find_impurity`` in ``predicate.is_pure_predicate`` returns
the same information for a single function.

With ``--exercise`` the CLI also calls each function with inputs generated from its annotations, each in a separate
sandboxed subprocess (``--calls``, ``--timeout`` and ``--jobs`` tune this). Each function is exercised ``--runs`` times (default 5) with fresh
random inputs; if the runs give different statuses the result is marked ``"flaky": true``, with the counts in ``statuses``. Add ``--failed`` to list and snapshot only the functions whose exercise ended in
``failed``, ``blocked``, ``timeout`` or ``crashed``, like ``complexipy --failed``. The sandbox runs in an empty temporary
directory with a minimal environment, and blocks file writes and deletes, spawning processes and network access. The
outcome per function is stored in the snapshot as ``exercise``, with status ``ok``, ``failed``, ``blocked``,
``not-exercisable``, ``timeout`` or ``crashed``. The sandbox is a guard against accidents, not a security boundary, and
the modules are still imported (executed) by the analysis itself.

Functions without retrievable source, such as builtins or C extensions, are not considered pure. The check doesn't
detect mutation of arguments, and it has no generators.

is_range_p
----------

This predicate tests if value is a range.

.. code-block:: python

    from predicate import is_range_p

    assert not is_range_p(0)
    assert is_range_p(range(5))

is_sentinel_p
-------------

This predicate tests if the value is a ``sentinel`` object (Python 3.15+). On older Python versions it always returns ``False``.

.. code-block:: python

    from predicate import is_sentinel_p

    MISSING = sentinel("MISSING")

    assert is_sentinel_p(MISSING)
    assert not is_sentinel_p(None)

is_sequence_p
-------------

This predicate tests if the value is a ``Sequence`` (list, tuple, str, bytes, range, etc.).
Note that ``dict`` and ``set`` are *not* sequences.

.. code-block:: python

    from predicate import is_sequence_p

    assert is_sequence_p([1, 2, 3])
    assert is_sequence_p((1, 2))
    assert is_sequence_p("hello")  # str is a sequence
    assert is_sequence_p(range(5))
    assert not is_sequence_p({1, 2, 3})
    assert not is_sequence_p({"key": "value"})

is_set_of_p
-----------

This predicate predicate tests if the value if a set, where all items in the set conform to
a given predicate.

.. code-block:: python

    from predicate import is_set_of_p, is_str_p

    is_set_of_str = is_set_of_p(is_str_p)

    assert not is_set_of_str({"one", "two", 3})
    assert is_set_of_str({"foo"})


is_set_p
--------

This predicate tests if the value is of type ``set``.

.. code-block:: python

    from predicate import is_set_p

    assert is_set_p({1, 2, 3})
    assert not is_set_p([1, 2, 3])
    assert not is_set_p(frozenset({1, 2, 3}))

is_str_p
--------

This predicate tests if the value is of type ``str``.

.. code-block:: python

    from predicate import is_str_p

    assert not is_str_p(3.14)
    assert is_str_p("foo")

is_sub_dict_of_p
----------------

This predicate tests if all items of a mapping are items of another mapping. This is the dict version of ``is_subset_p``. The values must be hashable. It is ``items_p(is_subset_p(set(other.items())))``.

.. code-block:: python

    from predicate import is_sub_dict_of_p

    assert is_sub_dict_of_p({"a": 1, "b": 2})({"a": 1})
    assert not is_sub_dict_of_p({"a": 1})({"a": 1, "c": 3})

is_subclass_p
-------------

This predicate tests if a class is a subclass of the given class.

.. code-block:: python

    from predicate import is_subclass_p

    is_int_subclass = is_subclass_p(int)

    assert is_int_subclass(bool)  # bool is a subclass of int
    assert not is_int_subclass(str)


is_subnormal_p
--------------

This predicate tests if the value is a subnormal float: non-zero, but smaller in magnitude than the smallest normal float.

.. code-block:: python

    from predicate import is_subnormal_p

    assert is_subnormal_p(5e-324)
    assert not is_subnormal_p(0.0)
    assert not is_subnormal_p(1.0)

is_super_dict_of_p
------------------

This predicate tests if a mapping contains all items of another mapping. This is the dict version of ``is_superset_p``, and the same as ``has_items_p``.

.. code-block:: python

    from predicate import is_super_dict_of_p

    assert is_super_dict_of_p({"a": 1})({"a": 1, "b": 2})
    assert not is_super_dict_of_p({"a": 1})({"b": 2})

is_template_p
-------------

This predicate tests if the value is a t-string ``Template`` (Python 3.14+). On older Python versions it always returns ``False``.

.. code-block:: python

    from predicate import is_template_p

    name = "world"

    assert is_template_p(t"hello {name}")
    assert not is_template_p(f"hello {name}")

is_time_p
---------

This predicate tests if the value is of type ``datetime.time``.

.. code-block:: python

    from datetime import time
    from predicate import is_time_p

    assert is_time_p(time(12, 30))
    assert is_time_p(time(0, 0, 0))
    assert not is_time_p("12:30")

is_timedelta_p
--------------

This predicate tests if the value is of type ``datetime.timedelta``.

.. code-block:: python

    from datetime import timedelta
    from predicate import is_timedelta_p

    assert is_timedelta_p(timedelta(days=1))
    assert is_timedelta_p(timedelta(seconds=3600))
    assert not is_timedelta_p(3600)

.. _is_truthy_p:

is_truthy_p
-----------

This predicate tests for truthy values, for example True, "foo", {"foo"}, [1], 13, etc.

.. code-block:: python

    from predicate import is_truthy_p

    assert is_truthy_p(1)
    assert is_truthy_p({"foo"})

is_tuple_of_p
-------------

This predicate tests if the value is a tuple of a specific structure, where each element matches
the corresponding predicate.

.. code-block:: python

    from predicate import is_tuple_of_p, is_int_p, is_str_p

    is_int_str_pair = is_tuple_of_p(is_int_p, is_str_p)

    assert is_int_str_pair((1, "hello"))
    assert not is_int_str_pair((1, 2))
    assert not is_int_str_pair((1, "hello", "extra"))

is_tuple_p
----------

This predicate tests if the value is of type ``tuple``.

.. code-block:: python

    from predicate import is_tuple_p

    assert is_tuple_p((1, 2, 3))
    assert is_tuple_p(())
    assert not is_tuple_p([1, 2, 3])

is_uuid_p
---------

This predicate tests if the value is of type ``UUID``.

.. code-block:: python

    from uuid import UUID, uuid4
    from predicate import is_uuid_p

    assert is_uuid_p(uuid4())
    assert is_uuid_p(UUID("12345678-1234-5678-1234-567812345678"))
    assert not is_uuid_p("12345678-1234-5678-1234-567812345678")

items_p
-------

This predicate applies a predicate to the items of a mapping, as a collection of ``(key, value)`` pairs. A value that is not a mapping gives False.

.. code-block:: python

    from predicate import is_superset_p, items_p

    has_a_1 = items_p(is_superset_p({("a", 1)}))

    assert has_a_1({"a": 1, "b": 2})
    assert not has_a_1({"a": 2})

juxt_p
------

This predicate applies multiple predicates to the same value, collects the boolean results, and then evaluates
those results with an ``evaluate`` predicate.

In the simplest case, check if a value satisfies exactly two of four predicates:

.. code-block:: python

    from predicate import count_p, eq_p, is_int_p, is_str_p, juxt_p

    p1 = is_int_p
    p2 = is_str_p
    p3 = eq_p(2)
    p4 = eq_p("foo")

    two_true = count_p(predicate=eq_p(True), length_p=eq_p(2))

    predicate = juxt_p(p1, p2, p3, p4, evaluate=two_true)

    assert predicate(2)  # is_int_p and eq_p(2) are both True
    assert predicate("foo")  # is_str_p and eq_p("foo") are both True
    assert not predicate(1)  # only is_int_p is True

``juxt_p`` also works with predicates that themselves accept iterables, enabling compound checks on the
same input in a single predicate:

.. code-block:: python

    from predicate import all_p, count_p, eq_p, exactly_one_p, is_int_p, juxt_p

    all_int = all_p(is_int_p)
    three_zeros = count_p(predicate=eq_p(0), length_p=eq_p(3))
    one_true = exactly_one_p(predicate=eq_p(True))

    predicate = juxt_p(all_int, three_zeros, evaluate=one_true)

    assert predicate([1, 2, 3, 4])  # all ints, not 3 zeros → exactly one True
    assert not predicate(
        [1, 0, 2, 0, 3, 0]
    )  # all ints and 3 zeros → both True, so one_true fails


keys_p
------

This predicate applies a predicate to the keys of a mapping. The keys behave like a set, so set predicates such as ``is_subset_p``, ``is_superset_p``, ``intersects_p`` and ``eq_p`` work. A value that is not a mapping gives False.

.. code-block:: python

    from predicate import is_subset_p, keys_p

    only_a_and_b = keys_p(is_subset_p({"a", "b"}))

    assert only_a_and_b({"a": 1})
    assert not only_a_and_b({"c": 1})

le_p
----

This predicates tests for less than or equal a value.

.. code-block:: python

    from predicate import le_p

    le_2 = le_p(2)

    assert le_2(2)
    assert not le_2(3)

lt_p
----

This predicates tests for less than a value.

.. code-block:: python

    from predicate import lt_p

    lt_2 = lt_p(2)

    assert not lt_2(2)
    assert lt_2(1)

match_p
-------

This predicate tests if a sequence matches a series of predicates in order.
Each predicate in the series is applied to the corresponding element.

.. code-block:: python

    from predicate import is_int_p, is_str_p, match_p

    int_then_str = match_p(is_int_p, is_str_p)

    assert int_then_str([1, "hello"])
    assert not int_then_str([1, 2])
    assert not int_then_str(["hello", 1])

ne_p
----

This predicate tests for non equality


.. code-block:: python

    from predicate import ne_p

    ne_2 = ne_p(2)

    assert not ne_2(2)
    assert ne_2(3)


neg_p
-----

This predicate tests if a number is negative (strictly less than zero).

.. code-block:: python

    from predicate import neg_p

    assert neg_p(-1)
    assert not neg_p(0)
    assert not neg_p(1)

only_keys_p
-----------

This predicate tests if a mapping contains no keys other than the given ones. It is ``keys_p(is_subset_p(set(keys)))``.

.. code-block:: python

    from predicate import only_keys_p

    assert only_keys_p("a", "b")({"a": 1})
    assert not only_keys_p("a", "b")({"a": 1, "c": 2})

optional_keys_p
---------------

This predicate is ``required_keys_p`` with the optional keys as the positional arguments, and the required keys as the ``required`` argument.

.. code-block:: python

    from predicate import optional_keys_p

    predicate = optional_keys_p("b", required=("a",))

    assert predicate({"a": 1})
    assert predicate({"a": 1, "b": 2})
    assert not predicate({"b": 2})

pos_p
-----

This predicate tests if a number is positive (strictly greater than zero).

.. code-block:: python

    from predicate import pos_p

    assert pos_p(1)
    assert not pos_p(0)
    assert not pos_p(-1)

raises_p
--------

This predicate tests if a callable (thunk) raises an exception when called.
Returns True if calling the thunk raises any exception, False otherwise.
Both synchronous and async callables are supported.

.. code-block:: python

    from predicate import raises_p

    assert raises_p(lambda: 1 / 0)
    assert raises_p(lambda: int("x"))
    assert not raises_p(lambda: 1)

Async functions are also supported:

.. code-block:: python

    async def fetch():
        raise ConnectionError("unreachable")

    async def ok():
        return 42

    assert raises_p(fetch)
    assert not raises_p(ok)

raises_exception_p
------------------

This predicate tests if a callable raises a specific exception type when called.
Returns True only if the exact exception type (or a subclass of it) is raised.
Both synchronous and async callables are supported.

.. code-block:: python

    from predicate import raises_exception_p

    assert raises_exception_p(ValueError)(lambda: int("x"))
    assert raises_exception_p(Exception)(lambda: 1 / 0)    # ZeroDivisionError is a subclass of Exception
    assert not raises_exception_p(ValueError)(lambda: 1 / 0)  # wrong exception type
    assert not raises_exception_p(ValueError)(lambda: 1)       # no exception raised

    async def async_value_error():
        raise ValueError("bad input")

    assert raises_exception_p(ValueError)(async_value_error)

recur_p
-------

This predicate checks a sequence by comparing each element with the one before it. The ``predicate_n`` argument is
a function that takes an element and returns the predicate its successor must satisfy; the sequence matches if
this holds for every adjacent pair.

For example, a sequence is sorted if every element is greater than or equal to the previous one. Since ``ge_p(a)``
is satisfied by values greater than or equal to ``a``, ``ge_p`` itself can be used as ``predicate_n``:

.. code-block:: python

    from predicate import ge_p, gt_p, eq_p, recur_p

    is_sorted = recur_p(ge_p)
    assert is_sorted([1, 2, 2, 5])
    assert not is_sorted([3, 1])

    strictly_increasing = recur_p(gt_p)
    assert strictly_increasing([1, 2, 3])
    assert not strictly_increasing([1, 2, 2])

    all_equal = recur_p(eq_p)
    assert all_equal([4, 4, 4])
    assert not all_equal([4, 4, 5])

``predicate_n`` can be any function from an element to a predicate:

.. code-block:: python

    from predicate import eq_p, recur_p

    doubling = recur_p(lambda a: eq_p(a * 2))
    assert doubling([1, 2, 4, 8])
    assert not doubling([1, 2, 5])

Sequences without pairs are handled separately. The empty sequence matches if ``empty`` is ``True`` (the default),
and a sequence with one element matches if it satisfies ``predicate_1`` (by default ``always_true_p``):

.. code-block:: python

    from predicate import ge_p, is_int_p, recur_p

    assert recur_p(ge_p)([])
    assert not recur_p(ge_p, empty=False)([])

    assert recur_p(ge_p, predicate_1=is_int_p)([1])
    assert not recur_p(ge_p, predicate_1=is_int_p)(["a"])

``recur_p`` also works with ``generate_true``, which generates sequences where every element satisfies the predicate
built from its predecessor, and with ``generate_false``, which generates sequences with a pair that breaks it (or the
empty or one-element cases that don't match). For predicates that alternate between different conditions, see ``mutual_recur_p``.

reduce_p
--------

The reduce_p predicate threads an accumulator through an iterable. For each element x, it calls
fn(acc, x) which returns a (new_acc, predicate) tuple. The element x must satisfy the returned
predicate, and the accumulator advances for the next element. Returns True if all elements pass, or if
the iterable is empty.

.. code-block:: python

    import sys
    from predicate import reduce_p, ge_p

    is_sorted_p = reduce_p(fn=lambda acc, x: (x, ge_p(acc)), initial=-sys.maxsize - 1)

    assert is_sorted_p([])
    assert is_sorted_p([1, 2, 3])
    assert not is_sorted_p([1, 3, 2])

.. code-block:: python

    from predicate import reduce_p, eq_p, always_true_p

    is_interval_3_p = reduce_p(fn=lambda acc, x: (x, eq_p(acc + 3) if acc else always_true_p), initial=None)

    assert is_interval_3_p([1, 4, 7])
    assert not is_interval_3_p([1, 3])

Both synchronous and async callables are supported.

.. code-block:: python

    import sys
    from predicate import reduce_p, ge_p

    async def sorted_step(acc, x):
        return x, ge_p(acc)

    is_sorted_p = reduce_p(fn=sorted_step, initial=-sys.maxsize - 1)

    assert is_sorted_p([1, 2, 3])
    assert not is_sorted_p([3, 1, 2])

regex_p
-------

This predicate tests if a string matches a regular expression pattern.

.. code-block:: python

    from predicate import regex_p

    is_phone = regex_p(r"\d{3}-\d{4}")

    assert is_phone("555-1234")
    assert not is_phone("hello")

required_keys_p
---------------

This predicate models a ``TypedDict``: a mapping must have all required keys, and may have the optional keys, but no other keys. It is ``keys_p(is_superset_p(required) & is_subset_p(required | optional))``.

.. code-block:: python

    from predicate import required_keys_p

    predicate = required_keys_p("a", optional=("b",))

    assert predicate({"a": 1})
    assert predicate({"a": 1, "b": 2})
    assert not predicate({"b": 2})
    assert not predicate({"a": 1, "c": 3})

same_keys_as_p
--------------

This predicate tests if a mapping has exactly the keys of another mapping. The keys are taken when the predicate is created.

.. code-block:: python

    from predicate import same_keys_as_p

    assert same_keys_as_p({"a": 1, "b": 2})({"b": 0, "a": 0})
    assert not same_keys_as_p({"a": 1})({"a": 1, "b": 2})

same_signature_p
----------------

This predicate tests if a function can be used in place of a given function, based on their signatures.
The candidate may return a more specific type and accept more general parameter types. Extra parameters
are only allowed if they're optional: a default value, ``*args`` or ``**kwargs``.

.. code-block:: python

    from predicate import same_signature_p

    def f(x: int) -> int | float: ...

    def ok_1(x: int | float) -> int: ...

    def ok_2(x: int, *, verbose: bool = False) -> float: ...

    def fail_1(y: int) -> int: ...

    def fail_2(x: str) -> int: ...

    predicate = same_signature_p(f)

    assert predicate(ok_1)
    assert predicate(ok_2)
    assert not predicate(fail_1)
    assert not predicate(fail_2)

Use ``explain`` to see why a function doesn't match:

.. code-block:: python

    from predicate import explain, same_signature_p

    def f(x: int) -> None: ...

    def fail_1(x: int, /) -> None: ...

    explain(same_signature_p(f), fail_1)
    # {'result': False, 'reason': "Parameter 'x' is positional-only, expected positional or keyword"}

tee_p
-----

Predicate that always returns True, but is useful for handling side-effects.

.. code-block:: python

    from predicate import all_p, lt_p, tee_p

    log = tee_p(print)

    all_lt_2 = all_p(log | lt_p(2))


values_p
--------

This predicate applies a predicate to the values of a mapping, as a list. A value that is not a mapping gives False.

.. code-block:: python

    from predicate import all_p, is_int_p, values_p

    all_ints = values_p(all_p(is_int_p))

    assert all_ints({"a": 1, "b": 2})
    assert not all_ints({"a": 1, "b": "x"})

zero_p
------

Returns True of the value is zero, otherwise False.

.. code-block:: python

    from predicate import zero_p

    assert zero_p(0)

Recipes for dicts
-----------------

These are built from existing predicates, so they have no predicate of their own.

A flat or nested dict, using ``depth_le_p`` and ``depth_ge_p``. The depth counts the level of the values, so ``{"a": 1}``
has depth 2. An empty dict or list as a value does not count as a level, and tuples and sets are not followed.

.. code-block:: python

    from predicate import is_dict_p
    from predicate.standard_predicates import depth_ge_p, depth_le_p

    is_flat = is_dict_p & depth_le_p(2)
    is_nested = is_dict_p & depth_ge_p(3)

    assert is_flat({"a": 1})
    assert is_nested({"a": {"b": 1}})

A dependency between keys, as "not A or B". Note that ``implies_p`` is not used here: it tests if one *predicate* implies
another, not if a value satisfies an implication.

.. code-block:: python

    from predicate import eq_p, has_key_p

    # if there is a "city", there must be a "country" as well
    city_needs_country = ~has_key_p(eq_p("city")) | has_key_p(eq_p("country"))

    assert city_needs_country({"city": "Paris", "country": "France"})
    assert not city_needs_country({"city": "Paris"})

A dict with only string keys, using ``is_dict_of_p``.

.. code-block:: python

    from predicate import always_true_p, is_dict_of_p, is_str_p

    only_str_keys = is_dict_of_p((is_str_p, always_true_p))

    assert only_str_keys({"a": 1})
    assert not only_str_keys({1: "a"})

A ``TypedDict`` can be checked with ``is_struct_p``, which also rejects unknown keys.
