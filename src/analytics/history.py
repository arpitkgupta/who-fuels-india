"""Year-by-year comparison. Years are compared only over the same months."""
import math

import pandas as pd

from src.analytics import commodity as com
from src.analytics import indicators as ind


def comparable_years(basis: str, months: list[int]) -> list[str]:
    """Years for which every chosen calendar month has been collected."""
    have: dict[str, set] = {}
    for p in pd.period_range(com.settings_first(), com.settings_last(), freq="M"):
        have.setdefault(com.year_label(p, basis), set()).add(p.month)
    return [y for y, m in have.items() if set(months) <= m]


def pick(records: pd.DataFrame, basis: str, months: list[int], years: list[str]) -> pd.DataFrame:
    """Records in the chosen months and years, with the year in `label`."""
    d = records[records.period.dt.month.isin(months)]
    d = d.assign(label=[com.year_label(p, basis) for p in d.period])
    return d[d.label.isin(years)]


def annual(picked: pd.DataFrame, years: list[str]) -> pd.DataFrame:
    """Quantity (tonnes), bills and US$ per tonne. The price leaves suspect records out."""
    out = picked.groupby("label").agg(quantity=("quantity_tonnes", "sum"), usd_million=("usd_million", "sum"), inr_crore=("inr_crore", "sum"))
    clean = picked[~picked.suspect].groupby("label")[["usd_million", "quantity_tonnes"]].sum()
    out["price"] = clean.usd_million * 1e6 / clean.quantity_tonnes.where(clean.quantity_tonnes > 0)
    return out.reindex(years)


def yearly_growth(first: float, last: float, years: int) -> float:
    """Compound growth a year, percent."""
    if years < 1 or pd.isna(first) or pd.isna(last) or first <= 0 or last <= 0:
        return math.nan
    return ((last / first) ** (1 / years) - 1) * 100


def bill_effects(picked: pd.DataFrame, years: list[str]) -> pd.DataFrame:
    """Split each year's change in the US$ bill (US$ million) into volume and price.

    Volume effect = change in tonnes x average of the two prices; price effect =
    change in price x average of the two tonnages. They add up to the change
    exactly. Suspect records are left out, so the change can differ from the
    published bill in those years.
    """
    clean = picked[~picked.suspect].groupby("label")[["usd_million", "quantity_tonnes"]].sum().reindex(years)
    q, p = clean.quantity_tonnes, clean.usd_million / clean.quantity_tonnes.where(clean.quantity_tonnes > 0)
    return pd.DataFrame({"Volume": q.diff() * (p + p.shift()) / 2, "Price": p.diff() * (q + q.shift()) / 2}).iloc[1:]


def share_change(picked: pd.DataFrame, first: str, last: str, measure: str) -> pd.DataFrame:
    """Each supplier's percentage share in two years, and the change in points.

    A share is blank where no imports are recorded. The change counts that as 0% of what was recorded.
    """
    column = com.MEASURES[measure]
    a, b = (ind.shares(picked[picked.label.eq(y)].groupby("country")[column].sum()) for y in (first, last))
    t = pd.DataFrame({first: a, last: b})
    return t.assign(change=t[last].fillna(0.0) - t[first].fillna(0.0)).sort_values(last, ascending=False, kind="stable")
