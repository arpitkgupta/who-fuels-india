"""Rules tested on small synthetic tables, then the real processed tables."""
import csv
import gzip
import hashlib

import pandas as pd
import pytest

from config import settings
from config.commodity_config import SCM_PER_TONNE_LNG
from src.analytics import commodity as com
from config.commodity_config import KNOWN_SOURCE_ERRORS
from src.validation.checks import CHECKS, run_checks
from src.validation.reconciliation import compare


def _row(**kw):
    base = {"module": "crude_oil", "hs_code": "27090010", "country": "Iraq", "country_source": "IRAQ", "country_mapped": True,
            "year": 2026, "month": 10, "quantity_tonnes": 1e6, "usd_million": 500.0, "inr_crore": 4200.0}
    return {**base, **kw}


def _checks(*rows):
    issues = run_checks(pd.DataFrame(rows), (2026, 10))
    return set(issues[issues.check != "missing_period"].check)


def test_clean_row_passes():
    assert _checks(_row()) == set()


@pytest.mark.parametrize("change,check", [
    ({"quantity_tonnes": 1e9}, "implausible_unit_value_month"), ({"quantity_tonnes": 1e3}, "implausible_unit_value_month"),
    ({"usd_million": -1.0}, "negative_value"), ({"month": 11}, "invalid_period"), ({"country_mapped": False}, "unmapped_country"),
    ({"usd_million": 0.0}, "quantity_without_value"), ({"quantity_tonnes": 0.0}, "value_without_quantity"),
    ({"inr_crore": None}, "missing_value"), ({"country": "Unspecified"}, "unspecified_country"),
    ({"financial_year": "2025-26"}, "wrong_financial_year")])
def test_bad_rows_are_flagged(change, check):
    assert check in _checks(_row(**change))


def test_duplicates_and_gaps_are_flagged():
    issues = run_checks(pd.DataFrame([_row(), _row()]), (2026, 10))
    assert (issues.check == "duplicate_record").sum() == 2
    assert ((issues.check == "missing_period") & (issues.module == "coal")).sum() == 118  # Jan 2017 to Oct 2026


def test_compare_grades_differences():
    a = pd.DataFrame({"k": [1, 2, 3], "value": [100.1, 103.0, 120.0]})
    b = pd.DataFrame({"k": [1, 2, 3], "value": [100.0, 100.0, 100.0]})
    assert compare(a, b, ["k"], "", "", "").result.tolist() == ["match", "minor", "material"]


needs_data = pytest.mark.skipif(not (settings.PROCESSED / "reconciliation.csv").exists(), reason="the government tables are not in this copy")


@needs_data
def test_processed_tables_have_no_errors():
    issues = pd.read_csv(settings.PROCESSED / "data_quality_issues.csv")
    errors = issues[issues.severity.eq("error")]
    assert errors.empty, errors.head(20).to_string()
    assert set(issues.check) <= set(CHECKS)  # the data quality page describes every check


@needs_data
def test_months_add_up_to_tradestat_cumulative():
    r = pd.read_csv(settings.PROCESSED / "reconciliation.csv", dtype={"hs_code": str})
    own = r[r.reference.eq("TradeStat cumulative") & (r.value_reference > 0.01)]
    assert len(own) > 100
    assert own.result.ne("material").all(), own[own.result.eq("material")].to_string()


@needs_data
def test_coal_matches_the_coal_directory():
    r = pd.read_csv(settings.PROCESSED / "reconciliation.csv")
    coal = r[r.reference.eq("Coal Directory 2024-25") & r.comparison.eq("Annual vs official") & r.measure.eq("quantity")]
    assert set(coal.financial_year) >= {"2017-18", "2020-21", "2021-22", "2024-25"}  # both sides of the unit change
    known = pd.Series(list(zip(coal.category, coal.financial_year)), index=coal.index).map(KNOWN_SOURCE_ERRORS)
    assert coal[known.isna()].difference_pct.abs().max() < 0.1, coal.to_string()
    # The documented exceptions must be exactly the documented size, or something else is wrong too.
    assert known.notna().sum() == len(KNOWN_SOURCE_ERRORS)
    assert (coal.difference - known).abs().max() < 0.01


@needs_data
def test_every_module_covers_every_month():
    im = pd.read_csv(settings.PROCESSED / "imports_monthly.csv", dtype={"hs_code": str})
    assert im.groupby("module").apply(lambda d: len(set(zip(d.year, d.month)))).to_dict() == {"coal": 118, "crude_oil": 118, "natural_gas": 118}
    steam = im[im.hs_code.eq("27011920")]
    assert len(set(zip(steam.year, steam.month))) == 118
    south_africa = im[im.suspect & im.country.eq("South Africa")]
    assert south_africa[["year", "month"]].values.tolist() == [[2021, 1]]


@pytest.mark.skipif(not settings.FETCH_LOG.exists(), reason="the original downloads are not in this copy")
def test_raw_files_match_their_logged_checksums():
    """A changed raw file means the archive was edited after download."""
    with open(settings.FETCH_LOG, encoding="utf-8") as f:
        log = list(csv.DictReader(f))
    assert len({r["file"] for r in log}) == len(log)
    for r in log:
        data = (settings.ROOT / r["file"]).read_bytes()
        content = gzip.decompress(data) if r["file"].endswith(".gz") else data
        assert hashlib.sha256(content).hexdigest() == r["sha256"], r["file"]
    logged = {r["file"] for r in log}
    stored = {p.relative_to(settings.ROOT).as_posix() for p in settings.RAW.rglob("*") if p.is_file() and p != settings.FETCH_LOG}
    assert stored == logged


@needs_data
def test_mospi_and_ppac_are_the_same_crude_series():
    """The yearly chart joins them, which is only right while they agree in every shared year."""
    national = com.load("national_supply_annual")
    m = national[national.module.eq("crude_oil")].pivot(index="financial_year", columns="series", values="value")
    p = com.ppac_crude_years(com.load("ppac_monthly"))
    shared = p.index.intersection(m.index)
    assert list(shared) == ["2023-24", "2024-25"]
    assert (p.imports - m.crude_net_imports).loc[shared].abs().max() < 0.01
    assert (p.production - m.crude_production).loc[shared].abs().max() < 0.01
    assert (p.processed - m.crude_processed).loc[shared].abs().max() < 0.51  # printed in whole million tonnes
    assert national.groupby("series").financial_year.agg(["min", "max", "size"]).values.tolist() == [["2015-16", "2024-25", 10]] * 11


@needs_data
def test_tradestat_crude_is_near_mospi_on_both_sides_of_the_unit_change():
    r = pd.read_csv(settings.PROCESSED / "reconciliation.csv")
    r = r[r.reference.eq("MoSPI crude imports")]
    assert list(r.financial_year) == [f"{y}-{(y + 1) % 100}" for y in range(2017, 2025)]
    assert r.difference_pct.abs().max() < 5


@needs_data
def test_derived_exchange_rate_matches_rbi():
    ours, rbi = (com.load(n).set_index("period").inr_per_usd for n in ("exchange_rate_monthly", "exchange_rate_rbi_monthly"))
    both = ours.index.intersection(rbi.index)
    assert len(both) == len(rbi) == 114 and rbi.index.is_unique
    assert (ours[both] / rbi[both] - 1).abs().max() < 0.0001


@needs_data
def test_mospi_and_ppac_are_the_same_gas_series():
    national, ppac = com.load("national_supply_annual"), com.load("ppac_monthly")
    m = national[national.module.eq("natural_gas")].pivot(index="financial_year", columns="series", values="value")
    p = com.ppac_gas_years(ppac)
    shared = p.index.intersection(m.index)
    assert list(shared) == ["2023-24", "2024-25"]
    assert (p.imports - m.gas_net_imports).loc[shared].abs().max() < 0.01
    assert (p.production - m.gas_net_production).loc[shared].abs().max() < 0.01
    assert (m.gas_gross_production > m.gas_net_production).all()
    assert set(national[national.module.eq("natural_gas")].unit) == {"billion cubic metres"}


@needs_data
def test_lng_conversion_is_ppacs_own_and_tradestat_is_near_mospi():
    p = com.load("ppac_monthly")
    volume, tonnes = (com.official_monthly(p, "lng_import_dgcis", m) for m in ("volume", "quantity"))
    assert (volume / tonnes / SCM_PER_TONNE_LNG - 1).abs().max() < 0.005
    r = pd.read_csv(settings.PROCESSED / "reconciliation.csv")
    r = r[r.reference.eq("MoSPI LNG imports (converted)")]
    assert list(r.financial_year) == [f"{y}-{(y + 1) % 100}" for y in range(2017, 2025)]
    assert r.difference_pct.abs().max() < 5


@needs_data
def test_mospi_coal_consumption_is_despatch_plus_imports():
    """The reason for the page's disclaimer. If this stops holding, the wording must change."""
    m = com.load("national_supply_annual").query("module == 'coal'").pivot(index="financial_year", columns="series", values="value")
    d = com.load("coal_directory_annual").pivot(index="financial_year", columns="series", values="value")
    assert (d.despatch_total + m.coal_imports - m.coal_consumption_mospi).abs().max() < 0.7  # printed in whole million tonnes
    assert (d.production_total + m.coal_imports - m.coal_exports - m.coal_stock_change - m.coal_availability).abs().max() < 0.02


@needs_data
def test_coal_directory_adds_up_and_agrees_with_other_official_figures():
    d = com.load("coal_directory_annual").pivot(index="financial_year", columns="series", values="value")
    for s in ("production", "despatch"):
        assert (d[f"{s}_coking"] + d[f"{s}_non_coking"] - d[f"{s}_total"]).abs().max() < 0.002
        assert (d[f"{s}_metallurgical"] < d[f"{s}_coking"]).all()
        reports = com.load(f"coal_{s}_monthly")
        march = reports[reports.month.eq(3)].assign(fy=lambda x: [com.year_label(p, "Financial") for p in x.period]).set_index("fy").ytd
        assert (march.drop("2025-26") - d[f"{s}_total"].reindex(march.index).drop("2025-26")).abs().max() < 0.15
        assert len(reports) == 52 and reports.period.is_unique  # August 2022 to November 2026, none missing
    old = com.load("coal_supply_annual").pivot(index="financial_year", columns="series", values="value")
    assert (old.coal_production - d.production_total).abs().max() < 0.02
    assert (old.coal_despatch - d.despatch_total).abs().max() < 0.41  # 2019-20 was revised by 0.406
    m = com.load("national_supply_annual").query("series == 'coal_imports'").set_index("financial_year").value
    o = com.load("coal_import_official_annual")
    o = o[o.source.eq("Coal Directory 2024-25") & o.category.eq("total_coal") & o.measure.eq("quantity_mt")].set_index("financial_year").value
    assert (m - o).abs().max() < 0.07


@needs_data
def test_energy_balance_follows_mospis_own_conversion_factors():
    """MoSPI's import figures equal the physical imports times the factors in its Annexure II, so they are read correctly."""
    b = com.load("energy_balance_annual")
    assert len(b) == 150 and not b.duplicated(["module", "flow", "financial_year"]).any() and b[b.provisional].financial_year.unique().tolist() == ["2024-25"]
    mtoe = b[b.flow.eq("imports")].pivot(index="financial_year", columns="module", values="value") / 1000
    m = com.load("national_supply_annual").pivot(index="financial_year", columns="series", values="value")
    assert (mtoe.crude_oil / (m.crude_net_imports * 42.789 / 41.868) - 1).abs().max() < 0.002
    gas = [38.52 if y < "2020-21" else 38.735 for y in m.index]
    assert (mtoe.natural_gas / (m.gas_net_imports * gas / 41.868) - 1).abs().max() < 0.005
    coal = [22008, 22014, 22214, 22035, 22098, 22507, 23272, 22257, 22418, 22522]  # kJ per kg of imported coal
    assert (mtoe.coal / (m.coal_imports * coal / 41868) - 1).abs().max() < 0.01


@needs_data
def test_each_country_has_one_name_and_one_code():
    d = com.load("imports_monthly")
    assert d.country_mapped.all() and d.country_source.notna().all()
    pairs = d[["country", "iso3"]].drop_duplicates()
    assert pairs.country.is_unique and pairs.iso3.dropna().is_unique and pairs[pairs.iso3.isna()].country.tolist() == ["Unspecified"]
    assert d.groupby("country_source").country.nunique().max() == 1


@needs_data
def test_rupee_and_dollar_bills_of_each_fuel_imply_one_exchange_rate():
    """Bills are added across fuels, so each fuel must have been converted at the same rate."""
    d = com.load("imports_monthly")
    rate = com.load("exchange_rate_monthly").set_index("period").inr_per_usd
    for m, g in d.groupby("module"):
        t = g.groupby("period")[["inr_crore", "usd_million"]].sum()
        assert ((t.inr_crore * 10 / t.usd_million) / rate - 1).abs().max() < 1e-4, m
