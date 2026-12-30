"""The scenario's arithmetic on small made-up records, where the right answer is easy to see."""
import pandas as pd
import pytest

from src.analytics import scenario


def records():
    row = lambda country, period, q, u: {"country": country, "period": pd.Period(period, "M"), "quantity_tonnes": q, "usd_million": u, "suspect": False}
    d = [row(c, p, q, u) for p in pd.period_range("2017-01", "2018-12", freq="M") for c, q, u in (("A", 60.0, 6.0), ("B", 30.0, 3.0), ("C", 10.0, 1.0))]
    return pd.DataFrame(d)


def test_scenario_arithmetic():
    d, w = records(), pd.period_range("2018-01", "2018-12", freq="M")
    r = scenario.cut(d, w, "A", 50)
    assert (r.lost, r.replaced, round(r.days, 6), round(r.rise, 6)) == (360, 360, 109.5, 75)
    assert r.others.extra.round(6).to_dict() == {"B": 270, "C": 90} and r.others.room.eq(0).all() and r.covered == 0
    assert r.new_bill == pytest.approx(r.bill)  # everyone charges the same
    assert scenario.cut(d, w, "A", 50, 100, 10).new_bill == pytest.approx(r.bill * 1.1)


def test_replay_scores_the_rule():
    d, w = records(), pd.period_range("2018-01", "2018-12", freq="M")
    d.loc[d.country.eq("A") & d.period.isin(w), "quantity_tonnes"] = 20.0  # A sells 40 less a month
    for country, extra in (("B", 10.0), ("C", 30.0)):
        d.loc[d.country.eq(country) & d.period.isin(w), "quantity_tonnes"] += extra
    t, right = scenario.replay(d, w, "A")
    assert t.actual.round(6).to_dict() == {"C": 360, "B": 120} and t.expected.round(6).to_dict() == {"C": 120, "B": 360}
    assert right == pytest.approx(50)
