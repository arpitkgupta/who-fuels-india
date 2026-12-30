import pandas as pd
import pytest

from src.cleaning.official_parser import prorated_months
from src.cleaning.tradestat_parser import parse_page
from src.ingestion.tradestat import control_months, query_months
from src.transformations.imports import build_imports, exchange_rate, kg_divisor
from src.utilities.periods import fy_from_end, fy_label, fy_month_to_calendar

# Synthetic page: invented numbers in TradeStat's layout, for testing only.
PAGE = """<h4>Import :: Commodity wise all Countries</h4><p>Commodity:&nbsp;27090010&nbsp;PETROLEUM  CRUDE&nbsp;Unit:&nbsp;KGS</p>
<p>Report Dated: 30 Dec 2026 || Values in {measure} || (F) Final</p><table>
<tr><th>S.No.</th><th>Country</th><th>Oct-2025\n (R)</th><th>Oct-2026\n (F)</th><th>%Growth</th><th>Apr-Oct2025 (R)</th><th>Apr-Oct2026 (F)</th><th>%Growth</th></tr>
<tr><td>1</td><td>U S A</td><td>1,000</td><td>2,500</td><td>150</td><td>5,000</td><td>6,000</td><td>20</td></tr>
<tr><td>2</td><td>IRAQ</td><td>0</td><td></td><td>-</td><td>10</td><td>-</td><td>-</td></tr>
<tr><td></td><td>Total</td><td>1,000.00</td><td>2,500.00</td><td>150</td><td>5,010.00</td><td>6,000.00</td><td>20</td></tr></table>"""


def test_parse_page():
    page = parse_page(PAGE.format(measure="Quantity"))
    assert (page["hs_code"], page["measure"]) == ("27090010", "quantity")
    assert page["periods"] == [(2025, 10, "R"), (2026, 10, "F")]
    assert page["rows"][0] == ("U S A", [1000, 2500, 5000, 6000])
    assert page["rows"][1][1] == [0, None, 10, None]  # zero and missing stay different
    assert page["total"] == [1000, 2500, 5010, 6000]


@pytest.mark.parametrize("text,measure", [("US $ Million", "usd_million"), ("₹ Crore", "inr_crore")])
def test_parse_page_measures(text, measure):
    assert parse_page(PAGE.format(measure=text))["measure"] == measure


def test_parse_page_rejects_error_pages():
    with pytest.raises(ValueError):
        parse_page("<html>Server busy</html>")
    assert parse_page('Import :: Commodity wise all Countries <input name="cwacimHSCODE">') is None


def test_queries_cover_every_month_once():
    covered = [p for y, m in query_months() for p in ((y, m), (y - 1, m))]
    wanted = {(y, m) for y in range(2017, 2027) for m in range(1, 13)} - {(2026, 11), (2026, 12)}
    assert wanted <= set(covered)
    assert set(control_months()) <= set(query_months())


def test_financial_year():
    assert fy_label(2025, 3) == "2024-25"
    assert fy_label(2025, 4) == "2025-26"
    assert fy_label(1999, 4) == "1999-00"
    assert fy_from_end(2025) == "2024-25"
    assert fy_month_to_calendar(2024, 4) == (2024, 4)
    assert fy_month_to_calendar(2024, 1) == (2025, 1)


@pytest.mark.parametrize("hs,year,month,divisor", [
    ("27090000", 2021, 3, 1), ("27090000", 2021, 4, 1000), ("27011910", 2018, 12, 1),
    ("27011910", 2022, 1, 1000), ("27111100", 2018, 1, 1000)])
def test_unit_rule(hs, year, month, divisor):
    assert kg_divisor(hs, year, month) == divisor


def _rows(name="IRAQ", queried=202610, year=2026, quantity=5000.0, usd=2.0, inr=17.0):
    return [{"hs_code": "27090010", "measure": k, "year": year, "month": 10, "queried": queried, "country_source": name,
             "status": "F", "value": v} for k, v in (("quantity", quantity), ("usd_million", usd), ("inr_crore", inr))]


def test_build_imports_converts_and_keeps_latest():
    df = build_imports(pd.DataFrame(_rows(queried=202510, quantity=1.0) + _rows() + _rows("ATLANTIS") + _rows("OMAN", quantity=0.0, usd=0.0, inr=0.0)))
    assert len(df) == 2  # the all-zero row is dropped
    iraq = df[df.country.eq("Iraq")].iloc[0]
    assert (iraq.quantity_reported, iraq.quantity_tonnes, iraq.financial_year) == (5000, 5, "2026-27")
    unknown = df[~df.country_mapped].iloc[0]
    assert unknown.country == "ATLANTIS"
    assert exchange_rate(df).inr_per_usd.iloc[0] == pytest.approx(85.0)


def test_prorated_months():
    assert prorated_months("Figures provisional, DGCIS data is prorated for October 2026 to November 2026.") == {(2026, 10), (2026, 11)}
    assert prorated_months("* Provisional**LNG Import Data for the month of Nov'26 is as per prorated DGCIS data") == {(2026, 11)}
    assert prorated_months("Data is provisional") == set()
