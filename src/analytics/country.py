"""One supplier country's place in India's imports. Everything here comes from TradeStat."""
import math

import pandas as pd

from src.analytics import commodity as com
from src.analytics import indicators as ind

MIN_TONNES = 10_000  # below this, a price per tonne says little: samples and part cargoes


def rank(by_supplier: pd.Series, country: str) -> int | None:
    """One more than the number of suppliers that sold more, so equal suppliers share a rank (1, 2, 2, 4).

    Unspecified origin is not ranked. Sums are rounded first, because adding the
    same amounts in a different order can differ in the last binary digit.
    """
    s = by_supplier.drop(ind.NO_ORIGIN, errors="ignore").round(6)
    return int((s > s[country]).sum()) + 1 if country in s.index else None


def rank_text(by_supplier: pd.Series, country: str, missing: str) -> str:
    """ "3 of 59", "Joint 3 of 59" for a tie, or `missing` if the country sold none."""
    place = rank(by_supplier, country)
    if place is None:
        return missing
    s = by_supplier.drop(ind.NO_ORIGIN, errors="ignore").round(6)
    return f"{'Joint ' if (s == s[country]).sum() > 1 else ''}{place} of {len(s)}"


def share(by_supplier: pd.Series, country: str) -> float:
    """Percentage of the total; zero if the country sold none, missing if nobody did."""
    total = by_supplier.sum()
    return by_supplier.get(country, 0.0) / total * 100 if total > 0 else math.nan


def yearly_shares(records: pd.DataFrame, country: str, basis: str) -> pd.DataFrame:
    """The country's percentage of the quantity of each fuel (column `module`) by year. Missing, not zero, where no imports are recorded."""
    label = pd.Series([com.year_label(p, basis) for p in records.period], index=records.index, name="label")
    total = records.groupby([label, "module"]).quantity_tonnes.sum().unstack()
    own = records[records.country.eq(country)].groupby([label, "module"]).quantity_tonnes.sum().unstack()
    return own.reindex(index=total.index, columns=total.columns) / total * 100


def _price(records: pd.DataFrame) -> float:
    d = records[~records.suspect]
    return ind.unit_value(d.usd_million.sum(), d.quantity_tonnes.sum()) if d.quantity_tonnes.sum() >= MIN_TONNES else math.nan


def prices(records: pd.DataFrame, country: str) -> tuple[float, float]:
    """US$ per tonne paid to the country and to all other suppliers. Pass one kind of fuel at a time."""
    own = records.country.eq(country)
    return _price(records[own]), _price(records[~own])


def yearly_prices(records: pd.DataFrame, country: str, basis: str) -> pd.DataFrame:
    label = [com.year_label(p, basis) for p in records.period]
    return pd.DataFrame({y: prices(d, country) for y, d in records.groupby(label)}, index=[country, "All other suppliers"]).T


def odd_prices(records: pd.DataFrame, country: str | None = None) -> pd.DataFrame:
    """Months when a supplier's price was over twice, or under half, the median supplier's. Columns price and typical, US$ per tonne.

    They may be source errors or real: spot LNG and very heavy crude can differ this much. Nothing is removed.
    """
    g = records[~records.suspect].groupby(["period", "country"])[["quantity_tonnes", "usd_million"]].sum()
    g = g[g.quantity_tonnes >= MIN_TONNES]
    price = g.usd_million * 1e6 / g.quantity_tonnes
    d = pd.DataFrame({"price": price, "typical": price.groupby("period").transform("median")})
    d = d[(d.price > 2 * d.typical) | (d.price < d.typical / 2)]
    if country is None:
        return d.join(g.quantity_tonnes)
    return d[d.index.get_level_values("country") == country].droplevel("country")

