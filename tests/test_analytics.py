"""Indicators against hand-worked values. All inputs here are synthetic."""
import math

import pandas as pd
import pytest

from src.analytics import commodity as com
from src.analytics import cross
from src.analytics import country as cty
from src.analytics import history as his
from src.analytics import indicators as ind
from src.analytics import observations as obs
from src.utilities.periods import period_label


def months(start, n):
    return pd.period_range(start, periods=n, freq="M")


def test_pct_change():
    assert ind.pct_change(110, 100) == pytest.approx(10)
    assert ind.pct_change(0, 100) == -100
    assert math.isnan(ind.pct_change(5, 0)) and math.isnan(ind.pct_change(5, math.nan))


def test_growth_lines_up_months_and_keeps_gaps():
    s = pd.Series([100.0, 150.0, 75.0], index=pd.PeriodIndex(["2024-01", "2024-02", "2024-04"], freq="M"))
    g = ind.growth(s, 1)
    assert g["2024-02"] == pytest.approx(50)
    assert math.isnan(g["2024-03"]) and math.isnan(g["2024-04"])  # April must not be compared with February
    year = pd.Series(range(100, 113), index=months("2024-01", 13), dtype=float)
    assert ind.growth(year, 12)["2025-01"] == pytest.approx(12)


def test_window_total_is_missing_when_a_month_is():
    s = pd.Series([1.0, 2.0], index=months("2024-01", 2))
    assert ind.window_total(s, months("2024-01", 2)) == 3
    assert math.isnan(ind.window_total(s, months("2024-01", 3)))


def test_unit_value_and_dependency():
    assert ind.unit_value(50, 100_000) == 500
    assert math.isnan(ind.unit_value(50, 0))
    assert ind.import_dependency(90, 10) == 90
    assert math.isnan(ind.import_dependency(90, math.nan))


def test_shares_and_hhi():
    s = pd.Series({"A": 50.0, "B": 30.0, "C": 20.0})
    assert ind.shares(s).to_dict() == {"A": 50, "B": 30, "C": 20}
    assert ind.hhi(s) == pytest.approx(3800)
    assert ind.hhi(pd.Series({"A": 5.0})) == 10_000
    # Unspecified stays in the total but is not a supplier: 60^2 only.
    assert ind.hhi(pd.Series({"A": 60.0, "Unspecified": 40.0})) == pytest.approx(3600)


def _imports(start="2017-01", n=118, usd=10.0):
    p = months(start, n)
    return pd.DataFrame({"period": p, "country": "Iraq", "quantity_tonnes": 1000.0, "usd_million": usd, "inr_crore": 80.0, "suspect": False})


def _official(start="2023-04", n=44):
    return pd.DataFrame({"period": months(start, n), "quantity": 1100.0, "usd_million": 11.0, "inr_crore": 88.0,
                         "prorated": [False] * (n - 1) + [True]})


def test_headline_never_mixes_sources():
    fy24, fy25 = months("2023-04", 12), months("2024-04", 12)
    assert com.headline(_imports(), _official(), fy25).source == "PPAC"
    h = com.headline(_imports(), _official(), fy24)  # PPAC has no earlier year for this one
    assert (h.source, h.current["quantity"], h.earlier["quantity"]) == ("TradeStat", 12_000, 12_000)
    assert com.headline(_imports(), None, fy25).source == "TradeStat"
    assert com.headline(_imports(), _official(), months("2026-11", 1)).estimated


def test_supplier_without_trade_is_zero_not_missing():
    one = _imports("2024-04", 1)
    h = com.headline(one, None, months("2024-04", 3))
    assert h.current["quantity"] == 1000 and h.earlier["quantity"] == 0


def test_suspect_records_are_left_out_of_unit_values_only():
    d = pd.concat([_imports("2024-04", 1), _imports("2024-04", 1, usd=9999.0).assign(suspect=True)])
    assert com.monthly_unit_value(d).iloc[0] == pytest.approx(10_000)
    assert com.monthly(d, "usd_million").iloc[0] == pytest.approx(10_009)


def test_years_and_mix():
    d = pd.concat([_imports("2024-01", 6), _imports("2024-01", 6).assign(country="Oman", quantity_tonnes=3000.0)])
    y = com.by_year(d, "Financial")
    assert y.months.to_dict() == {"2023-24": 3, "2024-25": 3}
    mix = com.supplier_mix(d, "Calendar", "quantity", ["Iraq"])
    assert mix.loc["2024"].to_dict() == {"Iraq": 25, "Other": 75}


def test_yearly_sum_counts_months():
    t, n = com.yearly_sum(pd.DataFrame({"x": 1.0}, index=months("2024-03", 14)), "Financial")
    assert t.x.to_dict() == {"2023-24": 1, "2024-25": 12, "2025-26": 1}
    assert n.to_dict() == {"2023-24": 1, "2024-25": 12, "2025-26": 1}


def test_coal_annual_supply_uses_complete_years_only():
    directory, web = "Coal Directory 2024-25", "Ministry of Coal web table"
    official = pd.DataFrame([("2024-25", directory, 10.0, False), ("2024-25", web, 11.0, False), ("2025-26", web, 12.0, False), ("2026-27", web, 5.0, True)],
                            columns=["financial_year", "source", "value", "part_year"]).assign(category="total_coal", measure="quantity_mt")
    annual = pd.DataFrame({"financial_year": ["2024-25"], "series": "coal_production", "value": 100.0})
    reports = pd.DataFrame({"period": months("2025-04", 14), "value": 1.0, "ytd": 11.5})
    reports["month"] = [p.month for p in reports.period]
    t = com.coal_annual_supply(official, annual, reports)
    assert t.imports.to_dict() == {"2024-25": 10.0, "2025-26": 12.0}
    assert t.production.to_dict() == {"2024-25": 100.0, "2025-26": 11.5}


def test_combined_bill_names_the_fuel_that_moved_most():
    now, before = pd.Series({"A": 6000.0, "B": 4000.0}), pd.Series({"A": 5500.0, "B": 2500.0})
    text = obs.combined_bill(now, before)
    assert "rose 25.0%, or US$ 2.0 billion. B moved it most (US$ +1.5 billion)" in text[0]
    assert text[1].startswith("A made up 60.0%")
    assert obs.combined_bill(now, before * float("nan"))[0].startswith("A made up")


def test_country_share_rank_and_price():
    r = pd.DataFrame([("A", 60_000, 30.0, False), ("B", 20_000, 5.0, False), ("B", 90_000, 0.1, True), ("Unspecified", 100_000, 50.0, False), ("C", 10, 1.0, False)],
                     columns=["country", "quantity_tonnes", "usd_million", "suspect"]).assign(module="coal", period=months("2024-05", 1)[0])
    q = r.groupby("country").quantity_tonnes.sum()
    assert cty.rank(q, "B") == 1 and cty.rank(q, "A") == 2 and cty.rank(q, "Z") is None
    assert cty.share(q, "Z") == 0 and cty.share(q, "A") == pytest.approx(60_000 / 270_010 * 100)
    assert cty.prices(r, "B")[0] == pytest.approx(250)  # the suspect record is left out
    assert math.isnan(cty.prices(r, "C")[0])  # too small for a price
    assert cty.yearly_shares(r, "A", "Financial").loc["2024-25", "coal"] == pytest.approx(cty.share(q, "A"))


def test_odd_prices_compare_with_the_median_supplier():
    r = pd.DataFrame([("A", 50.0), ("B", 20.0), ("C", 21.0)], columns=["country", "usd_million"])
    r = r.assign(quantity_tonnes=50_000, suspect=False, period=months("2017-03", 1)[0])
    assert cty.odd_prices(r, "A").iloc[0].to_dict() == {"price": 1000.0, "typical": 420.0}
    assert cty.odd_prices(r, "B").empty


def test_comparable_years_need_every_chosen_month():
    whole = his.comparable_years("Financial", list(range(1, 13)))
    assert whole[0] == "2017-18" and whole[-1] == "2025-26"
    assert his.comparable_years("Financial", [4, 10])[-1] == "2026-27"
    assert his.comparable_years("Calendar", [11])[-1] == "2025"


def test_bill_effects_add_up_to_the_change():
    d = pd.DataFrame({"label": ["a", "b"], "usd_million": [100.0, 330.0], "quantity_tonnes": [1e6, 1.5e6], "suspect": False})
    e = his.bill_effects(d, ["a", "b"]).iloc[0]
    assert e.Volume == pytest.approx(0.5 * (100 + 220) / 2) and e.Price == pytest.approx(120 * (1 + 1.5) / 2)
    assert e.sum() == pytest.approx(230)


def test_yearly_growth():
    assert his.yearly_growth(100, 121, 2) == pytest.approx(10)
    assert math.isnan(his.yearly_growth(0, 5, 2))


def test_equal_suppliers_share_a_rank():
    s = pd.Series({"A": 5.0, "B": 9.0, "C": 5.0, "D": 1.0, "Unspecified": 50.0})
    assert [cty.rank(s, c) for c in "BACD"] == [1, 2, 2, 4]
    assert cty.rank_text(s, "C", "-") == "Joint 2 of 4" and cty.rank_text(s, "B", "-") == "1 of 4" and cty.rank_text(s, "Z", "None sold") == "None sold"
    assert cty.rank(s[::-1], "A") == cty.rank(s, "A")  # the order of the records does not matter


def test_rank_ignores_binary_rounding():
    s = pd.Series({"A": 0.1 + 0.2, "B": 0.3})  # 0.30000000000000004 against 0.3
    assert cty.rank(s, "A") == cty.rank(s, "B") == 1


def test_joint_largest_suppliers_are_all_named():
    s = pd.Series({"Oman": 40.0, "Iraq": 40.0, "Chile": 20.0})
    assert ind.leaders(s) == ["Oman", "Iraq"] and ind.leaders(pd.Series(dtype=float)) == []
    assert obs.suppliers(s, pd.Series(dtype=float))[0].startswith("Oman and Iraq were joint largest suppliers, each with 40.0%")
    assert obs.suppliers(pd.Series({"Unspecified": 3.0}), s) == []


def test_period_label_handles_missing_parts():
    nan = float("nan")
    assert period_label(2025, 4, "2025-26") == "2025-04"
    assert period_label(nan, 3, "2017-18") == "Apr 2017 to Mar 2018"  # a year-to-date total
    assert period_label(nan, 10, "2026-27") == "Apr 2026 to Oct 2026"
    assert period_label(nan, nan, "2024-25") == "2024-25"
    assert period_label(nan, nan, nan) == "Not stated" and period_label(2025, nan) == "2025"


def test_indicators_with_missing_or_invalid_values():
    nan = float("nan")
    assert all(math.isnan(ind.pct_change(a, b)) for a, b in ((nan, 1), (1, nan), (1, 0), (1, -5)))
    assert math.isnan(ind.unit_value(5, 0)) and math.isnan(ind.unit_value(5, nan))
    assert math.isnan(ind.import_dependency(nan, 5)) and math.isnan(ind.import_dependency(0, 0))
    assert math.isnan(ind.hhi(pd.Series({"A": 0.0})))
    gap = pd.Series([10.0, 20.0], index=pd.PeriodIndex(["2024-01", "2024-03"], freq="M"))
    assert ind.growth(gap, 1).isna().all()  # a missing month never counts as zero


def test_dependency_uses_yearly_figures_only_for_a_whole_year_months_cannot_cover():
    months = pd.period_range("2023-04", "2025-03", freq="M")
    supply = pd.DataFrame({"imports": 8.0, "production": 2.0}, index=months)
    annual = pd.DataFrame({"imports": [70.0, 90.0], "production": [30.0, 10.0]}, index=["2022-23", "2023-24"])
    year = lambda y: pd.period_range(f"{y}-04", periods=12, freq="M")
    assert com.dependency_pair(supply, annual, year(2024)) == (80.0, 80.0, False)  # months cover both years
    assert com.dependency_pair(supply, annual, year(2023)) == (90.0, 70.0, True)   # both from yearly figures, never one of each
    now, old, yearly = com.dependency_pair(supply, annual, year(2023)[:6])
    assert now == 80.0 and math.isnan(old) and not yearly                            # part of a year: months only
    assert math.isnan(com.dependency_pair(supply, None, year(2022))[0])


def test_diversification_counts():
    p = pd.Period("2024-05", "M")
    d = pd.DataFrame({"period": p, "country": ["A", "B", "C", "D", "E", "Unspecified"], "quantity_tonnes": [50.0, 20.0, 10.0, 9.5, 0.5, 10.0]})
    row = com.diversification(d, "Financial", "quantity").loc["2024-25"]
    assert (row.top_three, row.suppliers, row.major) == (80.0, 5, 4)


def test_price_links_compare_changes_not_levels():
    months = pd.period_range("2018-01", periods=60, freq="M")
    wave = pd.Series([10 + 3 * math.sin(i / 4) for i in range(60)], index=months)
    t = com.price_links(wave, {"Same": wave * 2, "Opposite": 1 / wave})
    assert t.loc["Same"].tolist() == pytest.approx([48, 1.0, 1.0])
    assert t.loc["Opposite", "all"] < -0.9


def test_market_counts_unspecified_only_in_the_total():
    m = cross.market(pd.Series({"A": 40.0, "B": 20.0, "C": 10.0, "D": 10.0, "E": 5.0, "F": 5.0, "Unspecified": 10.0}))
    assert (m["top_three"], m["top_five"], m["suppliers"], m["largest"]) == (70.0, 85.0, 6, "A") and m["hhi"] == pytest.approx(1600 + 400 + 200 + 50)
    assert cross.market(pd.Series(dtype=float))["suppliers"] == 0 and cross.market(pd.Series({"Unspecified": 5.0}))["largest"] == "None"


def test_combined_growth_skips_part_years():
    yearly = pd.DataFrame({"x": [1.0, 10.0, 12.0, 5.0], "y": [1.0, 10.0, 8.0, 5.0]}, index=["2016-17", "2017-18", "2018-19", "2019-20"])
    g = cross.bill_growth(yearly, pd.Series([3, 12, 12, 7], index=yearly.index))
    assert g.index.tolist() == ["2018-19"] and g.loc["2018-19"].round(6).tolist() == [20.0, -20.0, 0.0]


def test_combined_bill_is_missing_outside_the_months_held():
    bills = pd.DataFrame({"x": 1.0}, index=cross.every_month())
    assert cross.window_bills(bills, pd.period_range("2016-06", periods=12, freq="M")).isna().all()
    assert cross.composition(pd.DataFrame({"x": [0.0], "y": [0.0]})).isna().all(axis=None)


def test_trace_import_is_zero_and_no_import_is_blank():
    p = pd.Period("2024-05", "M")
    r = pd.DataFrame({"module": ["coal", "crude_oil", "coal"], "country": ["A", "A", "B"], "period": p, "quantity_tonnes": [2.0, 50.0, 98.0], "usd_million": [0.0, 5.0, 9.0], "inr_crore": [0.0, 40.0, 70.0]})
    t = cross.supplier_table(r, ["crude_oil", "natural_gas", "coal"], pd.period_range(p, p), "usd_million")
    assert t.loc["A", "coal"] == 0 and pd.isna(t.loc["B", "crude_oil"]) and t.natural_gas.isna().all()
    y = cross.country_years(r[r.country.eq("A")], r, "Financial")
    assert y["usd_million"].loc["2024-25", "coal"] == 0 and y["share"].loc["2024-25", "coal"] == pytest.approx(2)
    s = cty.yearly_shares(r, "B", "Financial").loc["2024-25"]
    assert s["coal"] == pytest.approx(98) and pd.isna(s["crude_oil"])
