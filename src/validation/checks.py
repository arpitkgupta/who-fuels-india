"""Data-quality checks on the tidy import table. Records are flagged, never deleted."""
import pandas as pd

from config.commodity_config import PLAUSIBLE_USD_PER_TONNE
from src.utilities.periods import fy_label

COLUMNS = ["check", "severity", "module", "hs_code", "country", "year", "month", "detail"]
# Every check, with its severity and what it looks for. Shown on the data quality page.
CHECKS = {
    "duplicate_record": ("error", "Same code, country and month twice"),
    "negative_value": ("error", "Negative quantity or value"),
    "invalid_period": ("error", "Month outside the collected range"),
    "wrong_financial_year": ("error", "Financial year does not match the month"),
    "missing_period": ("error", "A month with no imports of a fuel"),
    "unmapped_country": ("error", "Country name missing from the reference table"),
    "implausible_unit_value_month": ("error", "A whole month's price outside the plausible range: wrong unit"),
    "page_total_mismatch": ("error", "Country rows do not add up to the page's total"),
    "implausible_unit_value": ("warning", "One record's quantity and value cannot both be right"),
    "missing_value": ("warning", "Quantity or value absent from the source"),
    "quantity_without_value": ("warning", "Quantity recorded at zero value"),
    "value_without_quantity": ("warning", "Value recorded with zero quantity"),
    "unparsed_file": ("warning", "Downloaded file that could not be read"),
    "revised_between_pages": ("info", "Figure differs between two TradeStat pages"),
    "unspecified_country": ("info", "Origin not specified by the source"),
}
SMALL_TONNES = 1000  # below this, unit values are dominated by samples and rounding


def _issues(df: pd.DataFrame, check: str, severity: str, detail) -> pd.DataFrame:
    out = df.reindex(columns=["module", "hs_code", "country", "year", "month"]).copy()
    out["check"], out["severity"] = check, severity
    out["detail"] = [detail(r) for r in df.itertuples()] if len(df) else []
    return out[COLUMNS]


def monthly_unit_values(imports: pd.DataFrame) -> pd.DataFrame:
    g = imports.groupby(["module", "hs_code", "year", "month"], as_index=False)[["quantity_tonnes", "usd_million"]].sum()
    g["usd_per_tonne"] = g.usd_million * 1e6 / g.quantity_tonnes.where(g.quantity_tonnes > 0)
    return g


def _outside(df: pd.DataFrame) -> pd.Series:
    low = df.module.map(lambda m: PLAUSIBLE_USD_PER_TONNE[m][0])
    high = df.module.map(lambda m: PLAUSIBLE_USD_PER_TONNE[m][1])
    return df.usd_per_tonne.notna() & ~df.usd_per_tonne.between(low, high)


def suspect_records(imports: pd.DataFrame) -> pd.Series:
    """True where quantity and value cannot both be right. The figures are left unchanged."""
    rows = imports.assign(usd_per_tonne=imports.usd_million * 1e6 / imports.quantity_tonnes.where(imports.quantity_tonnes > 0))
    return _outside(rows) & (rows.quantity_tonnes >= SMALL_TONNES)


def run_checks(imports: pd.DataFrame, latest: tuple[int, int]) -> pd.DataFrame:
    found = []
    values = ["quantity_tonnes", "usd_million", "inr_crore"]

    dup = imports[imports.duplicated(["hs_code", "country", "year", "month"], keep=False)]
    found.append(_issues(dup, "duplicate_record", "error", lambda r: f"source name {r.country_source}"))
    neg = imports[(imports[values] < 0).any(axis=1)]
    found.append(_issues(neg, "negative_value", "error", lambda r: f"{r.quantity_tonnes} t, US$ {r.usd_million} m"))
    bad = imports[~imports.month.between(1, 12) | (imports.year * 100 + imports.month > latest[0] * 100 + latest[1])]
    found.append(_issues(bad, "invalid_period", "error", lambda r: "outside the collected range"))
    if "financial_year" in imports:
        wrong = imports[[fy != fy_label(y, m) for fy, y, m in zip(imports.financial_year, imports.year, imports.month)]]
        found.append(_issues(wrong, "wrong_financial_year", "error", lambda r: f"labelled {r.financial_year}"))
    unmapped = imports[~imports.country_mapped].drop_duplicates("country_source")
    found.append(_issues(unmapped, "unmapped_country", "error", lambda r: f"add {r.country_source!r} to countries.csv"))
    unspecified = imports[imports.country.eq("Unspecified")]
    found.append(_issues(unspecified, "unspecified_country", "info", lambda r: f"{r.quantity_tonnes:,.0f} t with no origin"))
    missing = imports[imports[values].isna().any(axis=1)]
    found.append(_issues(missing, "missing_value", "warning", lambda r: "a measure is absent from the source"))
    no_value = imports[(imports.quantity_tonnes >= SMALL_TONNES) & imports.usd_million.eq(0)]
    found.append(_issues(no_value, "quantity_without_value", "warning", lambda r: f"{r.quantity_tonnes:,.0f} t at zero value"))
    no_qty = imports[(imports.usd_million >= 1) & imports.quantity_tonnes.eq(0)]
    found.append(_issues(no_qty, "value_without_quantity", "warning", lambda r: f"US$ {r.usd_million} m with zero quantity"))

    # Unit check: the whole code-month failing means the unit rule is wrong; one country failing is an odd record.
    months = monthly_unit_values(imports)
    odd = months[_outside(months) & (months.quantity_tonnes >= SMALL_TONNES)]
    found.append(_issues(odd, "implausible_unit_value_month", "error", lambda r: f"US$ {r.usd_per_tonne:,.1f}/t: check unit"))
    rows = imports.assign(usd_per_tonne=imports.usd_million * 1e6 / imports.quantity_tonnes.where(imports.quantity_tonnes > 0))
    odd = rows[suspect_records(imports)]
    found.append(_issues(odd, "implausible_unit_value", "warning", lambda r: f"US$ {r.usd_per_tonne:,.1f}/t on {r.quantity_tonnes:,.0f} t"))

    # Every module must have trade in every month of the collected range.
    have = set(zip(imports.module, imports.year, imports.month))
    every = pd.period_range("2017-01", f"{latest[0]}-{latest[1]:02d}", freq="M")
    gaps = pd.DataFrame([{"module": m, "year": p.year, "month": p.month} for m in PLAUSIBLE_USD_PER_TONNE for p in every
                         if (m, p.year, p.month) not in have], columns=["module", "year", "month"])
    found.append(_issues(gaps, "missing_period", "error", lambda r: "no imports recorded"))
    found = [f for f in found if len(f)]
    return pd.concat(found, ignore_index=True) if found else pd.DataFrame(columns=COLUMNS)


def page_checks(rows: pd.DataFrame, totals: pd.DataFrame) -> pd.DataFrame:
    """Country rows against each page's own total, and revisions between overlapping pages."""
    out = []
    tolerance = (totals.value.abs() * 1e-6).clip(lower=1.0)  # rows are rounded to 0.01 or 1
    for r in totals[(totals.value.fillna(0) - totals.row_sum).abs() > tolerance].itertuples():
        out.append(("page_total_mismatch", "error", r.hs_code, None, r.year, r.month, f"{r.measure}: rows {r.row_sum:,.2f}, total {r.value:,.2f}"))
    wide = rows.groupby(["hs_code", "country_source", "year", "month", "measure"])["value"].agg(["min", "max"]).reset_index()
    for r in wide[wide["min"] != wide["max"]].itertuples():
        out.append(("revised_between_pages", "info", r.hs_code, r.country_source, r.year, r.month, f"{r.measure}: {r.min:,.2f} to {r.max:,.2f}"))
    df = pd.DataFrame(out, columns=["check", "severity", "hs_code", "country", "year", "month", "detail"])
    return df.reindex(columns=COLUMNS)
