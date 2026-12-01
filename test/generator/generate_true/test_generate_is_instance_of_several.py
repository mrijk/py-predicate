from more_itertools import take

from generator.generate_true.helpers import assert_generated_true
from predicate import generate_true, is_instance_p


def test_generate_is_instance_of_several_classes():
    predicate = is_instance_p(int, str)

    assert_generated_true(predicate)


def test_generate_is_instance_of_several_classes_covers_each_class():
    values = take(50, generate_true(is_instance_p(int, str)))

    assert {type(value) for value in values} == {int, str}
