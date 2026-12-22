from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis.errors import Unsatisfiable

from predicate import ge_le_p, ge_p, gt_lt_p, gt_p, le_p, lt_p
from predicate.hypothesis import from_predicate

predicates = {
    "date ge": ge_p(date(2020, 1, 1)),
    "date range": ge_le_p(date(2020, 1, 1), date(2020, 1, 31)),
    "date exclusive": gt_lt_p(date(2020, 1, 1), date(2020, 1, 3)),
    "datetime ge": ge_p(datetime(2020, 1, 1)),
    "datetime exclusive": gt_p(datetime(2020, 1, 1)) & lt_p(datetime(2020, 1, 1, 0, 0, 1)),
    "timedelta range": ge_le_p(timedelta(days=1), timedelta(days=2)),
    "timedelta gt": gt_p(timedelta(0)),
    "decimal range": ge_le_p(Decimal("0.5"), Decimal("1.5")),
    "decimal exclusive": gt_lt_p(Decimal(0), Decimal(1)),
    "decimal and int": ge_p(Decimal("0.5")) & le_p(10),
    "date combined": ge_p(date(2020, 1, 1)) & lt_p(date(2020, 6, 1)),
}


@pytest.mark.parametrize("predicate", predicates.values(), ids=predicates.keys())
def test_from_predicate_satisfies_predicate(predicate):
    @settings(max_examples=50)
    @given(from_predicate(predicate))
    def check(x):
        assert predicate(x)

    check()


@pytest.mark.parametrize(
    "predicate",
    [
        gt_lt_p(date(2020, 1, 1), date(2020, 1, 2)),
        gt_p(date.max),
        lt_p(date.min),
        gt_lt_p(Decimal(1), Decimal(1)),
        ge_p(date(2020, 1, 1)) & le_p(5),
        ge_p(date(2020, 1, 1)) & ge_p(5),
        le_p(date(2020, 1, 1)) & le_p(Decimal(1)),
        ge_p(date(2020, 1, 1)) & le_p(datetime(2021, 1, 1)),
    ],
)
def test_unsatisfiable_bounds_generate_nothing(predicate):
    @given(from_predicate(predicate))
    def check(x):
        raise AssertionError("generated a value for an empty range")

    with pytest.raises(Unsatisfiable, match="empty strategy"):
        check()
