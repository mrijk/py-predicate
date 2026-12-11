from predicate.spec.exercise.arguments import capture_old, generate_values


def test_generate_values_without_return_predicate():
    from predicate import is_int_p

    return_p, values = generate_values({"args": {"x": is_int_p}}, 3)

    assert return_p("anything")
    assert len(values) == 3


def test_capture_old_skips_arguments_that_are_not_generated():

    spec = {"args": {}, "snapshot": {"x": list, "missing": list}}

    assert capture_old(spec, {"x": [1]}) == {"x": [1]}
