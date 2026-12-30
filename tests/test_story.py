"""The scenario and the story's headlines, checked against an independent calculation."""
import pytest

import recalc as rc
from src.analytics import commodity as com
from src.analytics import cross, scenario

LATEST = list(rc.LATEST)
FY = lambda y: range(y * 12 + 3, y * 12 + 15)


def share(module, window, country):
    s = rc.by_country(rc.rows(module, window), "q")
    return s.get(country, 0) / sum(s.values()) * 100


def test_headlines_are_still_true():
    """The titles are fixed words. If new data breaks one of these, rewrite the title."""
    crude = com.crude_annual_supply(com.load("national_supply_annual"), com.load("ppac_monthly")).iloc[-1]
    assert 85 <= crude.imports / (crude.imports + crude.production) * 100 < 95  # nine in ten
    assert share("crude_oil", FY(2021), "Russia") < 3
    s = rc.by_country(rc.rows("crude_oil", FY(2025)), "q")
    assert max(s, key=s.get) == "Russia"
    s = rc.by_country(rc.rows("crude_oil", FY(2021)), "q")
    assert max(s, key=s.get) == "Iraq"  # "the largest seller before"
    s = rc.by_country(rc.rows("natural_gas", LATEST), "q")
    assert max(s, key=s.get) != "Qatar"
    assert all(share("natural_gas", FY(y), "Qatar") > 35 for y in range(2017, 2026))  # "for years close to half"


@pytest.mark.parametrize("supplier, module, coking", [("Russia", "crude_oil", None), ("Qatar", "natural_gas", None), ("Indonesia", "coal", False)])
def test_scenario_on_the_real_records(supplier, module, coking):
    d = cross.traded(com.load("imports_monthly"))
    d = d[d.module.eq(module)]
    r = scenario.cut(d if coking is None else d[d.category.eq("coking") == coking], cross.every_month()[-12:], supplier, 50, 100, 20)
    rows = [x for x in rc.rows(module, LATEST) if not x["suspect"] and (coking is None or (x["category"] == "coking") == coking)]
    q = rc.by_country(rows, "q")
    lost = q[supplier] / 2
    assert r.lost == pytest.approx(lost)
    assert r.days == pytest.approx(lost / sum(q.values()) * 365)
    bill = 0
    for p in LATEST:
        month = [x for x in rows if x["p"] == p]
        own, rest = ([x for x in month if (x["country"] == supplier) == yes] for yes in (True, False))
        bill += rc.total(rest, "u") + rc.total(own, "u") / 2 + rc.total(own, "q") / 2 * rc.total(rest, "u") / rc.total(rest, "q")
    assert r.new_bill == pytest.approx(bill * 1.2)
