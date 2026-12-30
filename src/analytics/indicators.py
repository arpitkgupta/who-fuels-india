"""Indicator formulas shared by every commodity. Definitions: docs/methodology.md.

Monthly series are indexed by pandas monthly Periods. A missing month gives a
missing result, never zero.
"""
import math

import pandas as pd

BARRELS_PER_TONNE = 7.33  # world-average crude; an assumption, always labelled
MMBTU_PER_TONNE_LNG = 52.0  # trade convention (S&P Global); cargoes vary with composition
NO_ORIGIN = "Unspecified"


def pct_change(current: float, earlier: float) -> float:
    """Percentage change; missing if the earlier value is missing or not positive."""
    if pd.isna(current) or pd.isna(earlier) or earlier <= 0:
        return math.nan
    return (current / earlier - 1) * 100


def growth(monthly: pd.Series, months: int) -> pd.Series:
    """Change against the value `months` earlier: 1 for month-on-month, 12 for year-on-year."""
    s = monthly.reindex(pd.period_range(monthly.index.min(), monthly.index.max(), freq="M"))
    earlier = s.shift(months)
    return (s / earlier.where(earlier > 0) - 1) * 100


def window_total(monthly: pd.Series, window: pd.PeriodIndex) -> float:
    """Sum over the window; missing if any month is missing."""
    s = monthly.reindex(window)
    return math.nan if len(window) == 0 or s.isna().any() else float(s.sum())


def unit_value(usd_million: float, tonnes: float) -> float:
    """US$ per tonne."""
    return usd_million * 1e6 / tonnes if pd.notna(tonnes) and tonnes > 0 else math.nan


def shares(by_supplier: pd.Series) -> pd.Series:
    """Percentage of the total, largest first."""
    total = by_supplier.sum()
    result = by_supplier / total * 100 if total > 0 else by_supplier * math.nan
    return result.sort_values(ascending=False, kind="stable")


def leaders(by_supplier: pd.Series) -> list[str]:
    """The largest supplier, or every supplier tied for largest. Unspecified origin is left out."""
    s = by_supplier.drop(NO_ORIGIN, errors="ignore").round(6)
    return list(s.index[s.eq(s.max())]) if len(s) and s.max() > 0 else []


def hhi(by_supplier: pd.Series) -> float:
    """Supplier concentration, 0 to 10,000. Unspecified origin counts in the total but not as a supplier."""
    share = shares(by_supplier)
    return math.nan if share.isna().all() else float((share.drop(NO_ORIGIN, errors="ignore") ** 2).sum())


def import_dependency(imports: float, production: float) -> float:
    """Imports as a percentage of imports plus domestic production, both in the same unit."""
    supply = imports + production
    return imports / supply * 100 if pd.notna(supply) and supply > 0 else math.nan
