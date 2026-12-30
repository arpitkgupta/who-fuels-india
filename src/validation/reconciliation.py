"""Compare TradeStat with official totals. Differences are reported, never resolved silently."""
import pandas as pd

from config.commodity_config import SCM_PER_TONNE_LNG
from src.utilities.periods import fy_label

CLOSE, MODERATE = 0.5, 5.0  # per cent difference
MEASURE_UNITS = {"quantity": "million tonnes", "usd_million": "US$ million", "inr_crore": "Rs crore"}


def compare(left: pd.DataFrame, right: pd.DataFrame, keys: list[str], comparison: str, reference: str, reason: str) -> pd.DataFrame:
    df = left.merge(right, on=keys, suffixes=("_tradestat", "_reference"))
    df["difference"] = df.value_tradestat - df.value_reference
    df["difference_pct"] = (df.difference / df.value_reference.where(df.value_reference != 0) * 100).round(3)
    df["result"] = pd.cut(df.difference_pct.abs(), [-1, CLOSE, MODERATE, float("inf")], labels=["match", "minor", "material"]).astype(object)
    return df.assign(comparison=comparison, reference=reference, possible_reason=reason)


def _long(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    g = df.assign(quantity=df.quantity_tonnes / 1e6).groupby(keys)[list(MEASURE_UNITS)].sum().reset_index()
    return g.melt(keys, var_name="measure", value_name="value")


def own_cumulative(imports: pd.DataFrame, totals: pd.DataFrame, divisor) -> pd.DataFrame:
    """Sum of our months against TradeStat's own financial-year-to-date totals."""
    ref = totals.sort_values("queried").drop_duplicates(["hs_code", "measure", "year", "month"], keep="last").copy()
    # Only complete runs from April; our data starts in January 2017.
    ref = ref[(ref.year * 100 + ref.month >= 201704) & ref.month.isin([3, ref.loc[ref.queried.idxmax(), "month"]])]
    q = ref.measure.eq("quantity")
    ref.loc[q, "fytd"] = [v / divisor(h, y, m) / 1e6 for h, y, m, v in ref.loc[q, ["hs_code", "year", "month", "fytd"]].itertuples(index=False)]
    ref["financial_year"] = [fy_label(y, m) for y, m in zip(ref.year, ref.month)]
    fy_month = lambda m: (m - 4) % 12
    data = _long(imports, ["hs_code", "financial_year", "year", "month"])
    rows = []
    for r in ref[ref.fytd.fillna(0) > 0].itertuples():
        d = data[(data.hs_code == r.hs_code) & (data.measure == r.measure) & (data.financial_year == r.financial_year)
                 & (data.month.map(fy_month) <= fy_month(r.month))]
        rows.append({"hs_code": r.hs_code, "measure": r.measure, "financial_year": r.financial_year, "month": r.month,
                     "value_tradestat": d["value"].sum(), "value_reference": r.fytd})
    keys = ["hs_code", "measure", "financial_year", "month"]
    df = pd.DataFrame(rows)
    return compare(df[keys + ["value_tradestat"]].rename(columns={"value_tradestat": "value"}),
                   df[keys + ["value_reference"]].rename(columns={"value_reference": "value"}), keys,
                   "TradeStat months vs its own year-to-date", "TradeStat cumulative", "Later revisions to individual months")


def reconcile(imports: pd.DataFrame, totals: pd.DataFrame, ppac: pd.DataFrame, directory_annual: pd.DataFrame,
              directory_monthly: pd.DataFrame, ministry: pd.DataFrame, divisor, national: pd.DataFrame) -> pd.DataFrame:
    parts = [own_cumulative(imports, totals, divisor)]

    for module, series, name, reason in (
        ("crude_oil", "crude_import", "PPAC crude imports", "PPAC uses oil-company data and calls it provisional; DGCIS dates imports by customs entry"),
        ("natural_gas", "lng_import_dgcis", "PPAC LNG (DGCIS)", "Same origin (DGCIS), so not independent; revisions differ"),
    ):
        mine = imports[imports.module.eq(module) & (imports.category.ne("gaseous"))]
        ref = ppac[ppac.series.eq(series) & ppac.measure.isin(MEASURE_UNITS)].copy()
        ref.loc[ref.unit.eq("thousand tonnes"), "value"] /= 1000
        ref["module"] = module
        keys = ["module", "measure", "financial_year", "year", "month"]
        left, right = _long(mine, keys[:1] + keys[2:]), ref[keys + ["value"]]
        parts.append(compare(left, right, keys, "Monthly vs official", name, reason))
        both = left.merge(right, on=keys)  # annual comparison on months present in both
        full = both.groupby(["module", "measure", "financial_year"]).agg(n=("month", "size"), l=("value_x", "sum"), r=("value_y", "sum")).reset_index()
        full = full[full.n == 12]
        k = ["module", "measure", "financial_year"]
        parts.append(compare(full[k + ["l"]].rename(columns={"l": "value"}), full[k + ["r"]].rename(columns={"r": "value"}), k,
                             "Annual vs official", name, reason))

    coal = imports[imports.module.eq("coal")].copy()
    coal["category"] = coal.category.where(coal.category.eq("coking"), "non_coking")
    coal = pd.concat([coal, coal.assign(category="total_coal")])
    rename = {"quantity_mt": ("quantity", 1), "usd_million": ("usd_million", 1), "inr_million": ("inr_crore", 0.1)}

    def official(df):
        df = df[df.measure.isin(rename) & df.category.ne("coke_products")].copy()
        df["value"] *= df.measure.map(lambda m: rename[m][1])
        df["measure"] = df.measure.map(lambda m: rename[m][0])
        return df

    complete = coal.groupby("financial_year").month.nunique()
    complete = complete[complete == 12].index
    k = ["category", "measure", "financial_year"]
    annual = _long(coal[coal.financial_year.isin(complete)], k[:1] + k[2:])
    why = "Same origin (DGCIS); the Directory may use an earlier revision"
    parts.append(compare(annual, official(directory_annual)[k + ["value"]], k, "Annual vs official", "Coal Directory 2024-25", why))
    parts.append(compare(annual, official(ministry[~ministry.part_year])[k + ["value"]], k, "Annual vs official", "Ministry of Coal web table", why))
    k = ["category", "measure", "year", "month"]
    parts.append(compare(_long(coal, ["category", "year", "month"]), official(directory_monthly)[k + ["value"]], k,
                         "Monthly vs official", "Coal Directory 2024-25", why))

    # MoSPI's yearly figures go back before PPAC's. Only years we hold in full are compared.
    # Its gas is in billion cubic metres, converted here to million tonnes at PPAC's rate.
    k = ["module", "measure", "financial_year"]
    for module, series, units, name, reason in (
        ("crude_oil", "crude_net_imports", 1, "MoSPI crude imports",
         "MoSPI prints the Petroleum Ministry's figures, the same series as PPAC; DGCIS dates imports by customs entry"),
        ("natural_gas", "gas_net_imports", SCM_PER_TONNE_LNG / 1000, "MoSPI LNG imports (converted)",
         "MoSPI's billion cubic metres divided by 1.325; the Petroleum Ministry's older years differ from DGCIS"),
    ):
        d = imports[imports.module.eq(module) & imports.category.ne("gaseous")]
        held = d.groupby("financial_year").month.nunique()
        mine = _long(d[d.financial_year.isin(held[held == 12].index)], k[:1] + k[2:])
        ref = national[national.series.eq(series)].assign(measure="quantity", value=lambda x: x.value / units)
        parts.append(compare(mine, ref[k + ["value"]], k, "Annual vs official", name, reason))

    df = pd.concat(parts, ignore_index=True)
    df["module"] = df.module.fillna(df.hs_code.fillna("2701").map(lambda h: {"2709": "crude_oil", "2711": "natural_gas", "2701": "coal"}[h[:4]]))
    df["unit"] = df.measure.map(MEASURE_UNITS)
    return df[["comparison", "reference", "module", "category", "hs_code", "measure", "unit", "financial_year", "year", "month",
               "value_tradestat", "value_reference", "difference", "difference_pct", "result", "possible_reason"]]
