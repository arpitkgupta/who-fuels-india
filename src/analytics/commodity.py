"""Prepare processed tables for one commodity page."""
from dataclasses import dataclass

import pandas as pd

from config import settings
from src.analytics import indicators as ind
from src.utilities.periods import fy_label

# module -> (name, price unit, units per tonne)
FUELS = {"crude_oil": ("Crude oil", "barrel", ind.BARRELS_PER_TONNE), "natural_gas": ("LNG", "MMBtu", ind.MMBTU_PER_TONNE_LNG), "coal": ("Coal", "tonne", 1.0)}
MEASURES = {"quantity": "quantity_tonnes", "usd_million": "usd_million", "inr_crore": "inr_crore"}


def load(name: str) -> pd.DataFrame:
    """Read a processed table, with a monthly `period` column where it has months."""
    df = pd.read_csv(settings.PROCESSED / f"{name}.csv", dtype={"hs_code": str})
    if {"year", "month"} <= set(df.columns) and df[["year", "month"]].notna().all(axis=None):
        df["period"] = pd.PeriodIndex.from_fields(year=df.year, month=df.month, freq="M")
    return df


def year_label(period: pd.Period, basis: str) -> str:
    return fy_label(period.year, period.month) if basis == "Financial" else str(period.year)


def earlier_window(window: pd.PeriodIndex) -> pd.PeriodIndex:
    """The same months one year before, whether or not they are held."""
    return window - 12


def comparison_window(window: pd.PeriodIndex) -> pd.PeriodIndex:
    """The same months one year before, or no months at all unless TradeStat is held for every one.

    A total over no months is missing, so a change against a part period is never calculated.
    """
    before = earlier_window(window)
    return before if len(before) and before[0] >= settings_first() else before[:0]


def monthly(imports: pd.DataFrame, measure: str) -> pd.Series:
    return imports.groupby("period")[MEASURES[measure]].sum()


def by_supplier(imports: pd.DataFrame, window: pd.PeriodIndex, measure: str) -> pd.Series:
    d = imports[imports.period.isin(window)].groupby("country")[MEASURES[measure]].sum()
    return d[d > 0].sort_values(ascending=False, kind="stable")  # equal suppliers stay in alphabetical order


def supplier_comparison(imports: pd.DataFrame, window: pd.PeriodIndex, measure: str) -> pd.DataFrame:
    """Every supplier in the window or the same months a year earlier: amounts, shares, change in share, growth and a note.

    Blank means no imports are recorded, which is not a recorded zero: TradeStat keeps some imports too small to
    register by weight or value, and those stay 0. Growth needs a record in both periods. The change in share
    counts a supplier without a record as 0% of what was recorded. Without a complete earlier period there is no comparison.
    """
    before = comparison_window(window)
    now, old = (imports[imports.period.isin(w)].groupby("country")[MEASURES[measure]].sum() for w in (window, before))
    t = pd.DataFrame({"now": now, "before": old})
    t = t[(t.now > 0) | (t.before > 0)]
    t["share"], t["share_before"] = (t[c] / t[c].sum() * 100 for c in ("now", "before"))
    t["change"] = t.share.fillna(0.0) - t.share_before.fillna(0.0) if len(before) else float("nan")
    t["growth"] = [ind.pct_change(a, b) for a, b in zip(t.now, t.before)]
    t["note"] = ["Earlier period not held in full" if not len(before) else "No imports recorded in this period" if pd.isna(a)
                 else "No imports recorded a year earlier" if pd.isna(b) else "" for a, b in zip(t.now, t.before)]
    return t.sort_values("now", ascending=False, kind="stable")


def official_monthly(official: pd.DataFrame, series: str, measure: str, factor: float = 1.0) -> pd.Series:
    d = official[official.series.eq(series) & official.measure.eq(measure)]
    return d.set_index("period")["value"].sort_index() * factor


def monthly_unit_value(imports: pd.DataFrame) -> pd.Series:
    """US$ per tonne by month, leaving out records whose quantity and value cannot both be right."""
    g = imports[~imports.suspect].groupby("period")[["usd_million", "quantity_tonnes"]].sum()
    return g.usd_million * 1e6 / g.quantity_tonnes.where(g.quantity_tonnes > 0)


def by_year(imports: pd.DataFrame, basis: str) -> pd.DataFrame:
    """Annual totals with the number of months behind each."""
    d = imports.assign(label=[year_label(p, basis) for p in imports.period])
    out = d.groupby("label").agg(quantity=("quantity_tonnes", "sum"), usd_million=("usd_million", "sum"),
                                 inr_crore=("inr_crore", "sum"), first=("period", "min"), last=("period", "max"))
    out["months"] = [(b - a).n + 1 for a, b in zip(out["first"], out["last"])]
    return out


def yearly_sum(monthly_table: pd.DataFrame, basis: str) -> tuple[pd.DataFrame, pd.Series]:
    """Annual sums of monthly columns, and the number of months in each year."""
    label = [year_label(p, basis) for p in monthly_table.index]
    groups = monthly_table.groupby(label)
    return groups.sum(min_count=1), groups.size()


def coal_annual_supply(official: pd.DataFrame, annual: pd.DataFrame, reports: pd.DataFrame) -> pd.DataFrame:
    """Coal imports and production by complete financial year, million tonnes, from the Ministry of Coal.

    The Coal Directory comes first; years it does not cover yet use the Ministry's
    web table and the April-to-March production printed in its March report. (The sum
    of the months differs slightly, because single months are revised later.)
    """
    d = official[official.category.eq("total_coal") & official.measure.eq("quantity_mt") & ~official.part_year]
    by_source = d.pivot(index="financial_year", columns="source", values="value")
    imports = by_source["Coal Directory 2024-25"].combine_first(by_source["Ministry of Coal web table"])
    march = reports[reports.month.eq(3)]
    printed = pd.Series(march.ytd.values, index=[year_label(p, "Financial") for p in march.period])
    production = annual[annual.series.eq("coal_production")].set_index("financial_year").value
    production = production.combine_first(printed)
    return pd.DataFrame({"imports": imports, "production": production}).dropna()


def coal_balance(supply: pd.DataFrame, directory: pd.DataFrame, national: pd.DataFrame, despatch: pd.DataFrame) -> pd.DataFrame:
    """Coal by financial year, million tonnes: production, despatch, imports, exports, stock change, availability, consumption.

    `supply` is coal_annual_supply. Despatch is the Coal Directory's, then the April-to-March
    figure printed in the Ministry's March report. The rest is MoSPI's. A year that a source has
    not published stays blank. `consumption` is MoSPI's indicator, despatch plus imports: it is
    not measured use, so it is never worked out here for a year MoSPI has not published.
    """
    final = directory[directory.series.eq("despatch_total")].set_index("financial_year").value
    march = despatch[despatch.month.eq(3)]
    printed = pd.Series(march.ytd.values, index=[year_label(p, "Financial") for p in march.period])
    m = national[national.module.eq("coal")].pivot(index="financial_year", columns="series", values="value")
    out = supply[["production", "imports"]].assign(despatch=final.combine_first(printed))
    for column, series in {"exports": "coal_exports", "stock_change": "coal_stock_change", "availability": "coal_availability", "consumption": "coal_consumption_mospi"}.items():
        out[column] = m[series]
    return out[["production", "despatch", "imports", "exports", "stock_change", "availability", "consumption"]]


def coal_type_dependency(official: pd.DataFrame, directory: pd.DataFrame) -> pd.DataFrame:
    """Import dependency (%) of coking and non-coking coal by financial year, by tonnage, from the Coal Directory."""
    d = official[official.measure.eq("quantity_mt") & official.source.eq("Coal Directory 2024-25")]
    imports = d.pivot(index="financial_year", columns="category", values="value")
    output = directory.pivot(index="financial_year", columns="series", values="value")
    return pd.DataFrame({k: imports[k] / (imports[k] + output[f"production_{k}"]) * 100 for k in ("coking", "non_coking")}).dropna()


def by_type(imports: pd.DataFrame, kinds: pd.Series, window: pd.PeriodIndex) -> pd.DataFrame:
    """Quantity, share, bill and price of each kind in the window, with changes on a year earlier. Prices leave out suspect records."""
    def total(w):
        d = imports[imports.period.isin(w)]
        t = d.groupby(kinds)[["quantity_tonnes", "usd_million", "inr_crore"]].sum()
        g = d[~d.suspect].groupby(kinds)[["quantity_tonnes", "usd_million"]].sum().reindex(t.index)  # blank for a kind with suspect records only
        return t.assign(price=[ind.unit_value(u, q) for u, q in zip(g.usd_million, g.quantity_tonnes)])
    now, old = total(window), total(comparison_window(window))
    old = old.reindex(now.index)
    now["share"] = now.quantity_tonnes / now.quantity_tonnes.sum() * 100
    now["growth"] = [ind.pct_change(a, b) for a, b in zip(now.quantity_tonnes, old.quantity_tonnes)]
    now["price_change"] = [ind.pct_change(a, b) for a, b in zip(now.price, old.price)]
    return now


def supplier_mix(imports: pd.DataFrame, basis: str, measure: str, named: list[str]) -> pd.DataFrame:
    """Percentage share per year of the named suppliers, with everyone else as Other."""
    d = imports.assign(label=[year_label(p, basis) for p in imports.period],
                       group=imports.country.where(imports.country.isin(named), "Other"))
    t = d.pivot_table(index="label", columns="group", values=MEASURES[measure], aggfunc="sum", fill_value=0.0)
    return t.div(t.sum(axis=1), axis=0).mul(100).reindex(columns=[*named, "Other"], fill_value=0.0)


def concentration(imports: pd.DataFrame, basis: str, measure: str) -> pd.Series:
    d = imports.assign(label=[year_label(p, basis) for p in imports.period])
    return d.groupby("label").apply(lambda g: ind.hhi(g.groupby("country")[MEASURES[measure]].sum()), include_groups=False)


def complete_years(basis: str) -> list[str]:
    """Years for which every month is held, oldest first."""
    label = pd.Series([year_label(p, basis) for p in pd.period_range(settings_first(), settings_last(), freq="M")])
    n = label.value_counts()
    return sorted(n.index[n == 12])


def yearly_change(imports: pd.DataFrame, basis: str) -> pd.DataFrame:
    """Percentage change on the year before in quantity, US$ bill and average price. Complete years only.

    The price leaves out suspect records; the quantity and the bill keep them, as elsewhere.
    Blank for a year without records and the year after it: nothing recorded is not a fall of 100%.
    """
    years = complete_years(basis)
    d = imports.assign(label=[year_label(p, basis) for p in imports.period])
    sums = lambda x: x.groupby("label")[["quantity_tonnes", "usd_million"]].sum().reindex(years)
    all_, clean = sums(d), sums(d[~d.suspect])
    t = pd.DataFrame({"quantity": all_.quantity_tonnes, "usd_million": all_.usd_million,
                      "price": [ind.unit_value(u, q) for u, q in zip(clean.usd_million, clean.quantity_tonnes)]}, index=years)
    return pd.DataFrame({c: [ind.pct_change(b, a) for a, b in zip(t[c], t[c].iloc[1:])] for c in t}, index=years[1:])


def diversification(imports: pd.DataFrame, basis: str, measure: str) -> pd.DataFrame:
    """By year: share of the three largest suppliers (%), number of suppliers, and number supplying at least 1%.

    Unspecified origin counts in the total but not as a supplier.
    """
    d = imports.assign(label=[year_label(p, basis) for p in imports.period])
    out = {}
    for label, g in d.groupby("label"):
        s = g.groupby("country")[MEASURES[measure]].sum()
        share = ind.shares(s[s > 0]).drop(ind.NO_ORIGIN, errors="ignore")
        out[label] = {"top_three": share.iloc[:3].sum() if len(share) else float("nan"), "suppliers": len(share), "major": int((share >= 1).sum())}
    return pd.DataFrame.from_dict(out, orient="index")


def dependency_pair(supply: pd.DataFrame, annual: pd.DataFrame | None, window: pd.PeriodIndex) -> tuple[float, float, bool]:
    """Import dependency now and a year earlier, and whether yearly figures were used.

    Monthly supply comes first. If it does not reach back far enough and the window is one
    whole financial year, yearly supply is used for both, so the two are always alike.
    """
    now, old = (ind.import_dependency(ind.window_total(supply.imports, w), ind.window_total(supply.production, w)) for w in (window, earlier_window(window)))
    if annual is None or not (pd.isna(now) or pd.isna(old)) or len(window) != 12 or window[0].month != 4:
        return now, old, False
    by_year_ = annual.imports / (annual.imports + annual.production) * 100
    year, before = (by_year_.get(year_label(w[0], "Financial"), float("nan")) for w in (window, earlier_window(window)))
    return (now, old, False) if pd.isna(year) else (year, before, True)


def crude_annual_supply(national: pd.DataFrame, ppac: pd.DataFrame) -> pd.DataFrame:
    """Crude imports, production and refinery throughput by financial year, million tonnes, with the source of each year.

    MoSPI for the years it prints, then PPAC for later complete years. They are one series:
    both come from the Petroleum Ministry and agree in every year they share (a test checks this).
    """
    m = national[national.module.eq("crude_oil")].pivot(index="financial_year", columns="series", values="value")
    m = m.rename(columns={"crude_net_imports": "imports", "crude_production": "production", "crude_processed": "processed"})
    p = ppac_crude_years(ppac)
    out = pd.concat([m.assign(source="MoSPI"), p[~p.index.isin(m.index)].assign(source="PPAC")])
    return out[["imports", "production", "processed", "source"]]


def gas_annual_supply(national: pd.DataFrame, ppac: pd.DataFrame) -> pd.DataFrame:
    """LNG imports and net gas production by financial year, billion cubic metres, with the source of each year.

    MoSPI, then PPAC for later complete years: one series, as for crude oil.
    """
    m = national[national.module.eq("natural_gas")].pivot(index="financial_year", columns="series", values="value")
    m = m.rename(columns={"gas_net_imports": "imports", "gas_net_production": "production"})
    p = ppac_gas_years(ppac)
    out = pd.concat([m.assign(source="MoSPI"), p[~p.index.isin(m.index)].assign(source="PPAC")])
    return out[["imports", "production", "source"]]


def ppac_gas_years(ppac: pd.DataFrame) -> pd.DataFrame:
    """PPAC's gas months added up, complete financial years only, billion cubic metres."""
    total, months = yearly_sum(gas_supply(ppac) / 1000, "Financial")
    return total[months == 12]


def price_links(paid: pd.Series, benchmarks: dict[str, pd.Series], recent: int = 36) -> pd.DataFrame:
    """How closely the price paid has moved with each benchmark: correlation of changes on a year earlier.

    Changes, not levels, because two prices that merely drift upward would look linked. The
    second column covers only the latest months, to show whether a link still holds.
    """
    ours = ind.growth(paid, 12)
    out = {}
    for name, b in benchmarks.items():
        t = pd.concat([ours, ind.growth(b, 12)], axis=1).dropna()
        out[name] = {"months": len(t), "all": t.iloc[:, 0].corr(t.iloc[:, 1]), "recent": t.iloc[-recent:, 0].corr(t.iloc[-recent:, 1])}
    return pd.DataFrame.from_dict(out, orient="index")


def supplier_prices(imports: pd.DataFrame, basis: str, countries: list[str], units_per_tonne: float) -> pd.DataFrame:
    """Average price by year (rows) and supplier (columns). Suspect records are left out."""
    d = imports[imports.country.isin(countries) & ~imports.suspect]
    d = d.assign(label=[year_label(p, basis) for p in d.period])
    t = d.groupby(["label", "country"])[["usd_million", "quantity_tonnes"]].sum()
    t = t[t.quantity_tonnes > 0]
    return (t.usd_million * 1e6 / t.quantity_tonnes / units_per_tonne).unstack().reindex(columns=countries)


def ppac_crude_years(ppac: pd.DataFrame) -> pd.DataFrame:
    """PPAC's crude months added up, complete financial years only, million tonnes."""
    t = crude_supply(ppac).assign(processed=official_monthly(ppac, "crude_processed", "quantity", 1 / 1000))
    total, months = yearly_sum(t, "Financial")
    return total[months == 12]


def source_gap(crude: pd.DataFrame, ppac: pd.DataFrame) -> pd.DataFrame:
    """TradeStat and PPAC crude imports by month, their difference and its running total, million tonnes."""
    t = pd.DataFrame({"tradestat": monthly(crude, "quantity") / 1e6, "ppac": crude_supply(ppac).imports}).dropna()
    t["gap"] = t.tradestat - t.ppac
    return t.assign(running=t.gap.cumsum())


@dataclass
class Headline:
    """Totals for a window and the same months a year earlier, all from one source."""
    source: str
    current: dict
    earlier: dict
    estimated: bool  # the publisher marks at least one month as prorated


def headline(imports: pd.DataFrame, official: pd.DataFrame | None, window: pd.PeriodIndex) -> Headline:
    """National totals. The official series is used only if it covers both periods, so sources are never mixed.

    `official` holds columns period, prorated, quantity (tonnes), usd_million, inr_crore.
    Pass None when a supplier filter is active: only TradeStat has countries.
    """
    before = comparison_window(window)
    if official is not None:
        o = official.set_index("period")
        current, earlier = ({m: ind.window_total(o[m], w) for m in MEASURES} for w in (window, before))
        if not any(pd.isna(v) for v in [*current.values(), *earlier.values()]):
            return Headline("PPAC", current, earlier, bool(o.prorated.reindex(window).any()))
    have = pd.period_range(settings_first(), settings_last(), freq="M")
    current, earlier = ({m: ind.window_total(monthly(imports, m).reindex(have, fill_value=0.0), w) for m in MEASURES}
                        for w in (window, before))
    return Headline("TradeStat", current, earlier, False)


def average_price(head: Headline, imports: pd.DataFrame, window: pd.PeriodIndex) -> tuple[float, float]:
    """US$ per tonne now and a year earlier, from the same source as the headline totals.

    TradeStat records marked suspect are left out, since their price is meaningless.
    """
    if head.source != "TradeStat":
        return tuple(ind.unit_value(d["usd_million"], d["quantity"]) for d in (head.current, head.earlier))
    clean = imports[~imports.suspect]
    parts = (clean[clean.period.isin(w)] for w in (window, comparison_window(window)))
    return tuple(ind.unit_value(d.usd_million.sum(), d.quantity_tonnes.sum()) for d in parts)


def settings_first() -> pd.Period:
    return pd.Period(year=settings.TRADESTAT_FIRST_YEAR - 1, month=1, freq="M")


def settings_last() -> pd.Period:
    return pd.Period(year=settings.TRADESTAT_LATEST[0], month=settings.TRADESTAT_LATEST[1], freq="M")


def crude_official(ppac: pd.DataFrame) -> pd.DataFrame:
    """PPAC crude imports in the shape `headline` expects."""
    d = ppac[ppac.series.eq("crude_import")]
    out = d.pivot(index="period", columns="measure", values="value")
    out["quantity"] *= 1000  # thousand tonnes to tonnes
    return out.assign(prorated=d.groupby("period").prorated.any()).reset_index()


# National supply by month: columns imports and production, in one unit per fuel.
def crude_supply(ppac: pd.DataFrame) -> pd.DataFrame:
    """Million tonnes, PPAC."""
    return pd.DataFrame({"imports": official_monthly(ppac, "crude_import", "quantity", 1 / 1000),
                         "production": official_monthly(ppac, "crude_production", "quantity")}).loc[:settings_last()]


def gas_supply(ppac: pd.DataFrame) -> pd.DataFrame:
    """MMSCM, both from the same PPAC report."""
    return pd.DataFrame({"imports": official_monthly(ppac, "lng_import", "quantity"),
                         "production": official_monthly(ppac, "gas_net_production", "quantity")}).loc[:settings_last()]


def coal_supply(coal: pd.DataFrame, reports: pd.DataFrame) -> pd.DataFrame:
    """Million tonnes, all coal types: TradeStat imports, Ministry of Coal production. Months not published stay empty."""
    every = pd.period_range(settings_first(), settings_last(), freq="M")
    return pd.DataFrame({"imports": monthly(coal, "quantity") / 1e6, "production": reports.set_index("period").value}).reindex(every)
