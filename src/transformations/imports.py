"""Build the tidy monthly import table from the stored TradeStat pages."""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from config import settings
from config.commodity_config import HS_CODES, MEASURES, TONNES_CHAPTERS, TONNES_UNTIL
from src.ingestion import tradestat
from src.utilities.periods import fy_label

KEYS = ["hs_code", "country_source", "year", "month"]


def kg_divisor(hs_code: str, year: int, month: int) -> int:
    """Number to divide a reported quantity by to get tonnes."""
    return 1 if hs_code[:4] in TONNES_CHAPTERS and (year, month) <= TONNES_UNTIL else 1000


def _read_code(hs: str) -> tuple[list, list]:
    rows, totals = [], []
    for y, m in sorted(set(tradestat.query_months()) | set(tradestat.control_months())):
        for measure in MEASURES:
            page = tradestat.load(hs, y, m, measure)
            if page is None:
                continue
            for col, (py, pm, tag) in enumerate(page["periods"]):
                base = {"hs_code": hs, "measure": measure, "year": py, "month": pm, "queried": y * 100 + m}
                totals.append({**base, "value": page["total"][col], "fytd": page["total"][col + 2],
                               "row_sum": sum(v[col] or 0 for _, v in page["rows"])})
                rows += [{**base, "country_source": name, "status": tag, "value": v[col]} for name, v in page["rows"]]
    return rows, totals


def read_pages(workers: int = 4) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every stored page as long tables: country rows and page totals."""
    rows, totals = [], []
    with ProcessPoolExecutor(workers) as pool:
        for r, t in pool.map(_read_code, HS_CODES):
            rows += r
            totals += t
    return pd.DataFrame(rows), pd.DataFrame(totals)


def build_imports(rows: pd.DataFrame) -> pd.DataFrame:
    """One row per code, country and month, with reported and standardised quantities.

    When two pages cover the same month, the later query wins (newer revision).
    Country-months where every measure is zero carry no trade and are dropped.
    """
    rows = rows.sort_values("queried").drop_duplicates(KEYS + ["measure"], keep="last")
    df = rows.pivot(index=KEYS, columns="measure", values="value").reset_index()
    status = rows.groupby(KEYS, as_index=False)["status"].agg(lambda s: "/".join(sorted(set(s))))
    df = df.merge(status, on=KEYS).rename(columns={"quantity": "quantity_reported"})
    df.columns.name = None
    df = df[df[["quantity_reported", "usd_million", "inr_crore"]].fillna(0).ne(0).any(axis=1)].copy()

    divisor = [kg_divisor(h, y, m) for h, y, m in zip(df.hs_code, df.year, df.month)]
    df["quantity_tonnes"] = df.quantity_reported / divisor
    df["reported_unit"] = ["t" if d == 1 else "kg" for d in divisor]
    df["module"] = df.hs_code.map(lambda h: HS_CODES[h].module)
    df["category"] = df.hs_code.map(lambda h: HS_CODES[h].category)
    df["financial_year"] = [fy_label(y, m) for y, m in zip(df.year, df.month)]

    countries = pd.read_csv(settings.REFERENCE / "countries.csv", keep_default_na=False)
    df = df.merge(countries, how="left", left_on="country_source", right_on="source_name")
    # An unmapped name keeps its source spelling and is flagged by validation.
    df["country_mapped"] = df.country.notna()
    df["country"] = df.country.fillna(df.country_source)
    columns = ["module", "category", "hs_code", "country", "iso3", "country_source", "country_mapped", "year", "month",
               "financial_year", "quantity_reported", "reported_unit", "quantity_tonnes", "usd_million", "inr_crore", "status"]
    return df[columns].sort_values(["module", "hs_code", "year", "month", "country"], ignore_index=True)


def exchange_rate(imports: pd.DataFrame) -> pd.DataFrame:
    """Monthly Rs per US$ implied by TradeStat's own rupee and dollar values."""
    g = imports.groupby(["year", "month"], as_index=False)[["inr_crore", "usd_million"]].sum()
    g["inr_per_usd"] = (g.inr_crore * 10 / g.usd_million).round(4)
    return g[["year", "month", "inr_per_usd"]].assign(source="Derived: TradeStat Rs value / US$ value")
