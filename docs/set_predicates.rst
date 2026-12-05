Set predicates
--------------

A collection of predicates that act on sets.

in_p
~~~~
Return True if the values are included in the container, otherwise False.

.. code-block:: python

    from predicate import in_p

    in_123 = in_p([1, 2, 3])

    assert not in_123(0)
    assert in_123(1)


intersects_p
~~~~~~~~~~~~
Return True if the value shares at least one element with the given set, otherwise False.

.. code-block:: python

    from predicate import intersects_p

    intersects_123 = intersects_p({1, 2, 3})

    assert not intersects_123([4, 5, 6])
    assert intersects_123([2, 4, 6])


is_subset_p
~~~~~~~~~~~
Return True if the value is a subset, otherwise False.

.. code-block:: python

    from predicate import is_subset_p

    sub_123 = is_subset_p({1, 2, 3})

    assert not sub_123({0, 1})
    assert sub_123({1, 2})


is_superset_p
~~~~~~~~~~~~~
Return True if the value is a superset, otherwise False.

.. code-block:: python

    from predicate import is_superset_p

    super_123 = is_superset_p({1, 2, 3})

    assert not super_123({1, 2, 4})
    assert super_123({1, 2, 3, 4})


is_real_subset_p
~~~~~~~~~~~~~~~~
Return True if the value is a real subset, otherwise False.

.. code-block:: python

    from predicate import is_real_subset_p

    sub_123 = is_real_subset_p({1, 2, 3})

    assert not sub_123({1, 2, 3})
    assert sub_123({1, 2})


is_real_superset_p
~~~~~~~~~~~~~~~~~~
Return True if the value is a real superset, otherwise False.

.. code-block:: python

    from predicate import is_real_superset_p

    super_123 = is_real_superset_p({1, 2, 3})

    assert not super_123({1, 2, 3})
    assert super_123({1, 2, 3, 4})


is_proper_subset_p, is_proper_superset_p
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Aliases of ``is_real_subset_p`` and ``is_real_superset_p``, using the standard mathematical names.

.. code-block:: python

    from predicate import is_proper_subset_p, is_proper_superset_p

    assert is_proper_subset_p({1, 2, 3})({1, 2})
    assert not is_proper_subset_p({1, 2, 3})({1, 2, 3})
    assert is_proper_superset_p({1, 2, 3})({1, 2, 3, 4})


not_in_p
~~~~~~~~
Return True if the values are not in the container, otherwise False.

.. code-block:: python

    from predicate import not_in_p

    not_in_123 = not_in_p([1, 2, 3])

    assert not_in_123(0)
    assert not not_in_123(1)


is_singleton_p
~~~~~~~~~~~~~~
Return True if the value has exactly one element, e.g. a set with a single member.

.. code-block:: python

    from predicate import is_singleton_p

    assert is_singleton_p({1})
    assert not is_singleton_p({1, 2})


is_set_like_p
~~~~~~~~~~~~~
Return True if the value is any ``collections.abc.Set``: a set, a frozenset, but also ``dict.keys()`` and ``dict.items()``.
Unlike ``is_set_p`` this is not limited to ``set``.

.. code-block:: python

    from predicate import is_set_like_p

    assert is_set_like_p({1, 2})
    assert is_set_like_p({"a": 1}.keys())
    assert not is_set_like_p([1, 2])


intersection_p, union_p, difference_p, symmetric_difference_p
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Apply a predicate to the result of a set operation with a given set. The value is converted to a set first,
so lists and tuples work as well. A value that can't be converted (not iterable, or unhashable elements) is False.

.. code-block:: python

    from predicate import difference_p, ge_p, has_length_p, intersection_p, is_empty_p

    # at least one element in common with {1, 2}
    overlaps = intersection_p({1, 2}, has_length_p(ge_p(1)))
    assert overlaps([2, 3])
    assert not overlaps([3])

    # nothing but 1 and 2: x - {1, 2} is empty
    only_1_2 = difference_p({1, 2}, is_empty_p)
    assert only_1_2({1})
    assert not only_1_2({1, 3})

Since the result is tested with a predicate, these compose with everything else, and ``generate_true`` and
``generate_false`` work for them as long as they work for the inner predicate.


equals_set_p
~~~~~~~~~~~~
Return True if the value, as a set, equals the given set. Unlike ``eq_p`` this also accepts lists and tuples.

.. code-block:: python

    from predicate import equals_set_p

    assert equals_set_p({1, 2, 3})([3, 1, 2, 2])
    assert not equals_set_p({1, 2, 3})([1, 2])


multiset_subset_p
~~~~~~~~~~~~~~~~~
The multiset version of ``is_subset_p``: no element occurs more often than in the given multiset (a Counter,
a mapping of counts, or any iterable).

.. code-block:: python

    from predicate import multiset_subset_p

    in_aab = multiset_subset_p("aab")

    assert in_aab("aa")
    assert not in_aab("abb")


is_partition_of_p
~~~~~~~~~~~~~~~~~
Return True if the value is a collection of non-empty, pairwise disjoint sets whose union is the given set.

.. code-block:: python

    from predicate import is_partition_of_p

    partition_123 = is_partition_of_p({1, 2, 3})

    assert partition_123([{1}, {2, 3}])
    assert not partition_123([{1, 2}, {2, 3}])  # not disjoint
