from predicate.spec.exercise_runner import capture_old, generate_values, take_async


async def _count_up():
    n = 0
    while True:
        yield n
        n += 1


async def test_take_async_stops_after_n_items():
    assert await take_async(_count_up(), 3) == [0, 1, 2]


async def test_take_async_nothing_for_zero():
    assert await take_async(_count_up(), 0) == []


async def test_take_async_stops_when_exhausted():
    async def two():
        yield 1
        yield 2

    assert await take_async(two(), 5) == [1, 2]


def test_generate_values_without_return_predicate():
    from predicate import is_int_p

    return_p, values = generate_values({"args": {"x": is_int_p}}, 3)

    assert return_p("anything")
    assert len(values) == 3


def test_capture_old_skips_arguments_that_are_not_generated():

    spec = {"args": {}, "snapshot": {"x": list, "missing": list}}

    assert capture_old(spec, {"x": [1]}) == {"x": [1]}


def test_verify_result_with_arguments_named_like_the_return_value_or_old():
    from predicate import always_true_p
    from predicate.spec.exercise_runner import verify_result

    seen = []

    def fn(**kwargs):
        seen.append(kwargs)
        return True

    # a parameter named like the return value (here '') or like old would be a duplicate keyword in the call
    spec = {"args": {}, "ret": always_true_p, "fn": fn, "ret_name": "", "snapshot": {"a": lambda v: v}}
    verify_result(spec, always_true_p, {"": 1, "old": 2}, 5, old={"a": 3})
    assert seen == [{"": 5, "old": {"a": 3}}]
