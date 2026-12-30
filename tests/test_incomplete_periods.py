"""Two faults an audit found in the first version, so that they cannot return.

1. FY 2017-18 was compared with January to March 2017, the only earlier months held.
2. A supplier without a record was shown as 0.00 with growth of -100%.
"""
import pandas as pd

import recalc as rc
from src.analytics import commodity as com
from src.analytics import cross


def test_comparison_window_needs_every_earlier_month():
    w = lambda a, b: pd.period_range(a, b, freq="M")
    assert list(com.comparison_window(w("2018-01", "2018-12"))) == list(w("2017-01", "2017-12"))
    assert list(com.comparison_window(w("2025-11", "2026-10"))) == list(w("2024-11", "2025-10"))
    for a, b in (("2017-04", "2018-03"), ("2017-12", "2018-01"), ("2017-01", "2026-10"), ("2017-01", "2017-12")):
        assert len(com.comparison_window(w(a, b))) == 0, (a, b)


def example():
    row = lambda country, period, q, u: {"country": country, "period": pd.Period(period, "M"), "quantity_tonnes": q, "usd_million": u, "inr_crore": u * 8, "suspect": False, "category": "x"}
    return pd.DataFrame([row("Both", "2024-05", 50.0, 1.0), row("Both", "2025-05", 100.0, 2.0), row("Stopped", "2024-05", 30.0, 1.0), row("Started", "2025-05", 40.0, 1.0),
                         row("Trace", "2024-05", 20.0, 1.0), row("Trace", "2025-05", 0.0, 0.01), row("Trace only", "2025-05", 0.0, 0.01)])


def test_recorded_zero_stays_zero():
    t = com.supplier_comparison(example(), pd.period_range("2025-05", "2025-05", freq="M"), "quantity")
    assert t.growth["Both"] == 100 and t.growth["Trace"] == -100  # a recorded zero is a real fall
    assert t.now["Trace"] == 0 and pd.isna(t.now["Stopped"]) and pd.isna(t.before["Started"])
    assert t.growth[["Stopped", "Started"]].isna().all() and "Trace only" not in t.index
    assert abs(t.change.sum()) < 1e-9 and abs(t.share.sum() - 100) < 1e-9  # totals and shares are as before


def test_growth_is_blank_after_a_year_without_records():
    imports = com.load("imports_monthly").query("module == 'crude_oil' and country == 'Iran'")
    g = com.yearly_change(imports, "Financial").quantity
    held = {rc.fy(r["p"]) for r in rc.rows("crude_oil", country="Iran")}
    for y in g.index:
        assert pd.isna(g[y]) == (not {int(y[:4]), int(y[:4]) - 1} <= held), y
    yearly = pd.DataFrame({"a": [5.0, 0.0, 4.0]}, index=["2018-19", "2019-20", "2020-21"])
    got = cross.bill_growth(yearly, pd.Series(12, index=yearly.index), pd.DataFrame({"a": [True, False, True]}, index=yearly.index))
    assert got.isna().all(axis=None)


def test_type_with_only_suspect_records_loses_only_its_own_price():
    d = example()
    d.loc[d.country.eq("Started"), ["category", "suspect"]] = ["y", True]
    t = com.by_type(d, d.category, pd.period_range("2025-05", "2025-05", freq="M"))
    assert pd.isna(t.price["y"]) and t.quantity_tonnes["y"] == 40
    assert abs(t.price["x"] - 2.02e6 / 100) < 1e-6
