"""What if a supplier sold India less? Arithmetic on the records held, not a forecast.

Suspect records are left out throughout, because prices and supplier records are both used.
"""
from dataclasses import dataclass

import pandas as pd

from src.analytics import commodity as com
from src.analytics import indicators as ind


@dataclass
class Result:
    lost: float            # tonnes the supplier no longer sells
    replaced: float        # tonnes bought elsewhere instead
    days: float            # the lost tonnes as days of average imports
    bill: float            # US$ million before
    new_bill: float        # US$ million after
    hhi: float
    new_hhi: float
    others: pd.DataFrame   # by remaining supplier: now, extra, best and room (tonnes)
    rise: float            # percentage by which every other supplier would have to sell more

    @property
    def covered(self) -> float:
        """Percentage of the replacement that suppliers could sell without passing their own best twelve months."""
        extra = self.others.extra
        return extra.clip(upper=self.others.room).sum() / extra.sum() * 100 if extra.sum() > 0 else float("nan")


def best_year(imports: pd.DataFrame, until: pd.Period) -> pd.Series:
    """Each supplier's largest total over any twelve months in a row up to `until`, tonnes."""
    d = imports[~imports.suspect & (imports.period <= until)]
    t = d.pivot_table(index="period", columns="country", values="quantity_tonnes", aggfunc="sum")
    every = pd.period_range(com.settings_first(), until, freq="M")
    return t.reindex(every).fillna(0.0).rolling(12).sum().max()


def cut(imports: pd.DataFrame, window: pd.PeriodIndex, supplier: str, fall: float, replaced: float = 100.0, price_rise: float = 0.0) -> Result:
    """`supplier` sells `fall` % less than in the window, and `replaced` % of that is bought from the others.

    Each other supplier adds in proportion to what it sells now. The replacement costs what the
    others charged in the same month, and `price_rise` % is then added to every price.
    """
    d = imports[~imports.suspect & imports.period.isin(window)]
    g = d.groupby("country")[["quantity_tonnes", "usd_million"]].sum()
    q, usd = g.quantity_tonnes, g.usd_million
    lost = q[supplier] * fall / 100
    again = lost * replaced / 100
    rest = q.drop([supplier, ind.NO_ORIGIN], errors="ignore")
    rest = rest[rest > 0]
    others = pd.DataFrame({"now": rest, "extra": rest / rest.sum() * again})
    others["best"] = best_year(imports, window[-1]).reindex(rest.index)
    others["room"] = (others.best - others.now).clip(lower=0.0)
    # Priced month by month: a supplier whose cargoes fell in dear months would otherwise look dear itself.
    m = d.assign(own=d.country.eq(supplier)).pivot_table(index="period", columns="own", values=["quantity_tonnes", "usd_million"], aggfunc="sum").reindex(window)
    price = (m.usd_million[False] / m.quantity_tonnes[False]).fillna(usd.drop(supplier).sum() / q.drop(supplier).sum())
    again_cost = (m.quantity_tonnes[True].fillna(0.0) * price).sum() * fall / 100 * replaced / 100
    new = q.add(others.extra, fill_value=0.0)
    new[supplier] -= lost
    bill = usd.sum()
    return Result(lost, again, lost / q.sum() * len(window) * 365 / 12, bill, (bill - usd[supplier] * fall / 100 + again_cost) * (1 + price_rise / 100),
                  ind.hhi(q), ind.hhi(new), others.sort_values("extra", ascending=False, kind="stable"), again / rest.sum() * 100)


def replay(imports: pd.DataFrame, window: pd.PeriodIndex, supplier: str) -> tuple[pd.DataFrame, float]:
    """A fall that happened: what the rule above would have added to each other supplier, and what each added (tonnes).

    Starts from the twelve months before `window` and uses the real fall. Also gives the percentage
    of the lost tonnes that the rule puts with the right supplier.
    """
    d = imports[~imports.suspect]
    before, after = (d[d.period.isin(w)].groupby("country").quantity_tonnes.sum() for w in (com.earlier_window(window), window))
    fall = (1 - after.get(supplier, 0.0) / before[supplier]) * 100
    expected = cut(imports, com.earlier_window(window), supplier, fall).others.extra
    actual = after.subtract(before, fill_value=0.0).drop([supplier, ind.NO_ORIGIN], errors="ignore")
    t = pd.DataFrame({"expected": expected, "actual": actual}).fillna(0.0)
    lost = before[supplier] - after.get(supplier, 0.0)
    return t.sort_values("actual", ascending=False, kind="stable"), t.min(axis=1).clip(lower=0.0).sum() / lost * 100
