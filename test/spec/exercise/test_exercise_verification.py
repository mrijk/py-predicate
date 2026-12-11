from predicate.spec.exercise.verification import verify_result


def test_verify_result_with_arguments_named_like_the_return_value_or_old():
    from predicate import always_true_p

    seen = []

    def fn(**kwargs):
        seen.append(kwargs)
        return True

    # a parameter named like the return value (here '') or like old would be a duplicate keyword in the call
    spec = {"args": {}, "ret": always_true_p, "fn": fn, "ret_name": "", "snapshot": {"a": lambda v: v}}
    verify_result(spec, always_true_p, {"": 1, "old": 2}, 5, old={"a": 3})
    assert seen == [{"": 5, "old": {"a": 3}}]
