"""Crude oil, LNG and coal side by side.

Bills are added, because each is in the same currency from the same source (TradeStat).
Quantities are never added: tonnes and cubic metres of different fuels hold different amounts
of energy. The one common physical measure is MoSPI's own energy balance, in tonnes of oil equivalent.
"""
import math

import pandas as pd

from src.analytics import commodity as com
from src.analytics import indicators as ind

NAMES = {m: f[0] for m, f in com.FUELS.items()}
SUPPLY_NAMES = {**NAMES, "natural_gas": "Natural gas"}  # supply and dependency cover all gas; imports are LNG
SUPPLY_UNITS = {"crude_oil": "Million tonnes", "natural_gas": "Billion cubic metres", "coal": "Million tonnes"}


def every_month() -> pd.PeriodIndex:
    return pd.period_range(com.settings_first(), com.settings_last(), freq="M")


def traded(imports: pd.DataFrame) -> pd.DataFrame:
    """Imports without the trace amounts of gas in gaseous state: the gas figures are LNG only."""
    return imports[imports.category != "gaseous"]


def monthly_supply(records: pd.DataFrame, ppac: pd.DataFrame, coal_reports: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """National imports and production by month for each fuel, each in its own unit. Pass every supplier."""
    return {"crude_oil": com.crude_supply(ppac), "natural_gas": com.gas_supply(ppac),
            "coal": com.coal_supply(records[records.module.eq("coal")], coal_reports)}


def yearly_supply(load) -> dict[str, pd.DataFrame]:
    """National imports and production by financial year for each fuel, as on that fuel's own page. `load` reads a table."""
    national, ppac = load("national_supply_annual"), load("ppac_monthly")
    coal = com.coal_annual_supply(load("coal_import_official_annual"), load("coal_supply_annual"), load("coal_production_monthly"))
    return {"crude_oil": com.crude_annual_supply(national, ppac), "natural_gas": com.gas_annual_supply(national, ppac), "coal": coal}


def yearly_dependency(supply: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Imports / (imports + production), %, by financial year (rows) and fuel (columns)."""
    return pd.DataFrame({m: s.imports / (s.imports + s.production) * 100 for m, s in supply.items()})


def coal_net_dependency(national: pd.DataFrame) -> pd.Series:
    """Coal: (imports - exports) / availability, %. Availability also takes out exports and stock changes. MoSPI."""
    m = national[national.module.eq("coal")].pivot(index="financial_year", columns="series", values="value")
    return (m.coal_imports - m.coal_exports) / m.coal_availability * 100


def monthly_bills(records: pd.DataFrame, modules: list[str], measure: str) -> pd.DataFrame:
    """Bill by month (rows) and fuel (columns). A month without a record is a month without imports."""
    return pd.DataFrame({m: com.monthly(records[records.module.eq(m)], measure) for m in modules}).reindex(every_month()).fillna(0.0)


def window_bills(bills: pd.DataFrame, window: pd.PeriodIndex) -> pd.Series:
    """Each fuel's bill over the window; missing if the window reaches outside the months held."""
    return pd.Series({m: ind.window_total(bills[m], window) for m in bills})


def composition(yearly: pd.DataFrame) -> pd.DataFrame:
    """Each fuel's percentage of the year's combined bill."""
    total = yearly.sum(axis=1)
    return yearly.div(total.where(total > 0), axis=0) * 100


def full_years(yearly: pd.DataFrame, months: pd.Series) -> pd.DataFrame:
    return yearly[months == 12]


def recorded_bill(bills: pd.DataFrame, records: pd.DataFrame) -> pd.Series:
    """All fuels' bill by month, blank in a month without any record, so that growth is not worked out from it."""
    return bills.sum(axis=1).where(bills.index.isin(records[records.module.isin(list(bills))].period))


def recorded_years(records: pd.DataFrame, modules: list[str], basis: str) -> pd.DataFrame:
    """Whether each fuel (column) has any record in each year (row)."""
    label = pd.Series([com.year_label(p, basis) for p in records.period], index=records.index)
    return pd.DataFrame({m: records[records.module.eq(m)].groupby(label).size() for m in modules}).gt(0)


def bill_growth(yearly: pd.DataFrame, months: pd.Series, recorded: pd.DataFrame | None = None) -> pd.DataFrame:
    """Change on the year before, %, for each fuel and the total. Complete years only.

    `recorded` has the same columns as `yearly`. A year in which it is false is left blank, not counted as a fall of 100%.
    """
    t = full_years(yearly, months)
    if recorded is not None:
        t = t.where(recorded.reindex(index=t.index, columns=t.columns, fill_value=False))
    t = t.assign(total=t.sum(axis=1, min_count=1))
    return pd.DataFrame({c: [ind.pct_change(b, a) for a, b in zip(t[c], t[c].iloc[1:])] for c in t}, index=t.index[1:])


def fuel_growth(records: pd.DataFrame, modules: list[str], basis: str) -> dict[str, pd.DataFrame]:
    """Yearly % change by fuel, one table each for quantity, usd_million and price."""
    by_fuel = {m: com.yearly_change(records[records.module.eq(m)], basis) for m in modules}
    return {k: pd.DataFrame({m: t[k] for m, t in by_fuel.items()}) for k in ("quantity", "usd_million", "price")}


def market(by_supplier: pd.Series) -> dict:
    """Concentration of one fuel's suppliers. Unspecified origin counts in the total but not as a supplier."""
    share = ind.shares(by_supplier).drop(ind.NO_ORIGIN, errors="ignore")
    if share.empty or share.isna().all():
        return {"hhi": math.nan, "top_three": math.nan, "top_five": math.nan, "suppliers": 0, "largest": "None", "largest_share": math.nan}
    return {"hhi": ind.hhi(by_supplier), "top_three": share.iloc[:3].sum(), "top_five": share.iloc[:5].sum(), "suppliers": len(share),
            "largest": " and ".join(ind.leaders(by_supplier)), "largest_share": share.iloc[0]}


def markets(records: pd.DataFrame, modules: list[str], window: pd.PeriodIndex) -> pd.DataFrame:
    """`market` for each fuel in the window, by quantity."""
    return pd.DataFrame({m: market(com.by_supplier(records[records.module.eq(m)], window, "quantity")) for m in modules}).T


def yearly_markets(records: pd.DataFrame, modules: list[str], basis: str) -> dict[str, pd.DataFrame]:
    """HHI, top-three and top-five share by year (rows) and fuel (columns), by quantity."""
    out = {k: {} for k in ("hhi", "top_three", "top_five")}
    for m in modules:
        d = records[records.module.eq(m)]
        label = pd.Series([com.year_label(p, basis) for p in d.period], index=d.index)
        t = {y: market(g[g > 0].droplevel(0)) for y, g in d.groupby([label, "country"]).quantity_tonnes.sum().groupby(level=0)}
        for k in out:
            out[k][m] = {y: v[k] for y, v in t.items()}
    return {k: pd.DataFrame(v) for k, v in out.items()}


def supplier_table(records: pd.DataFrame, modules: list[str], window: pd.PeriodIndex, measure: str) -> pd.DataFrame:
    """Suppliers (rows) by fuel (columns). Blank only where TradeStat has no record; a trace that rounds to zero stays 0."""
    d = records[records.period.isin(window) & records.module.isin(modules)]
    t = d.pivot_table(index="country", columns="module", values=com.MEASURES[measure], aggfunc="sum")
    return t.reindex(columns=modules)


def country_years(own: pd.DataFrame, records: pd.DataFrame, basis: str) -> pd.DataFrame:
    """One country by year: tonnes, US$ million and share of quantity for each fuel it has supplied. Blank only where there is no record."""
    label = lambda d: pd.Series([com.year_label(p, basis) for p in d.period], index=d.index, name="year")
    a = own.groupby([label(own), "module"])[["quantity_tonnes", "usd_million"]].sum().unstack()
    total = records.groupby([label(records), "module"]).quantity_tonnes.sum().unstack()
    a = a.reindex(total.index)
    return pd.concat({"quantity_tonnes": a.quantity_tonnes, "usd_million": a.usd_million, "share": a.quantity_tonnes / total[a.quantity_tonnes.columns] * 100}, axis=1)


def energy(balance: pd.DataFrame) -> pd.DataFrame:
    """The three fuels by energy, by financial year, million tonnes of oil equivalent, from MoSPI's energy balance.

    Imports of each fuel, then total imports, total production, and imports as a percentage of the two together.
    """
    t = balance.pivot(index="financial_year", columns=["flow", "module"], values="value") / 1000
    out = t["imports"][list(NAMES)].copy()
    out["imports"], out["production"] = out.sum(axis=1), t["production"][list(NAMES)].sum(axis=1)
    out["dependency"] = out.imports / (out.imports + out.production) * 100
    out.columns.name = None
    return out
