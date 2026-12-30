"""Write the JSON files the site reads. Their shape is described in docs/data.md.

    python -m src.export_web

Figures come from src/analytics. This file only picks, rounds and names them.
"""
import json
import math
from pathlib import Path

import pandas as pd

from config import settings
from config.commodity_config import KNOWN_SOURCE_ERRORS, PLAUSIBLE_USD_PER_TONNE
from src.analytics import commodity as com
from src.analytics import cross, scenario
from src.analytics import indicators as ind

OUT = settings.ROOT / "web" / "public" / "data"

# Coking and other coal are kept apart: one cannot replace the other, and their prices differ.
FUELS = {"crude_oil": ("Crude oil", "crude_oil", None), "lng": ("Liquefied natural gas (LNG)", "natural_gas", None),
         "coking_coal": ("Coking coal", "coal", True), "other_coal": ("Other coal", "coal", False)}
REAL_FALLS = [("lng", "Qatar", "2025-11"), ("crude_oil", "Iran", "2019-04"), ("crude_oil", "Iraq", "2025-11")]


def pick(records: pd.DataFrame, fuel: str) -> pd.DataFrame:
    """The import records of one of the site's four fuels."""
    _, module, coking = FUELS[fuel]
    d = records[records.module.eq(module)]
    return d if coking is None else d[d.category.eq("coking") == coking]


def number(value: float, decimals: int) -> float | None:
    """Rounded, or None where there is no figure. None is written as null, never as zero."""
    return None if pd.isna(value) or math.isinf(value) else round(float(value), decimals)


def numbers(values, decimals: int) -> list:
    return [number(v, decimals) for v in values]


def span(window: pd.PeriodIndex) -> dict:
    return {"from": str(window[0]), "to": str(window[-1])}


def revisable_from(records: pd.DataFrame) -> str | None:
    """First month that TradeStat marks F (final) and may still revise."""
    late = records[records.status.eq("F")].period
    return str(late.min()) if len(late) else None


def meta(records: pd.DataFrame) -> dict:
    every = cross.every_month()
    return {"months": {**span(every), "count": len(every)}, "importRecords": len(records),
            "sourceFiles": len(com.load("source_files"))}


def what_if(records: pd.DataFrame) -> dict:
    """What the browser needs to repeat `scenario.cut`, as totals: the monthly records themselves are not ours to publish."""
    window = cross.every_month()[-12:]
    fuels = []
    for fuel, (label, _, _) in FUELS.items():
        imports = pick(records, fuel)
        clean = imports[~imports.suspect & imports.period.isin(window)]
        total = clean.groupby("country").agg(iso3=("iso3", "first"), tonnes=("quantity_tonnes", "sum"), usd=("usd_million", "sum"))
        best = scenario.best_year(imports, window[-1])
        suppliers = []
        for c in com.by_supplier(clean, window, "quantity").index.drop(ind.NO_ORIGIN, errors="ignore"):
            gone = scenario.cut(imports, window, c, 100)
            suppliers.append({"country": c, "iso3": total.iso3[c], "tonnes": number(total.tonnes[c], 3), "usdMillion": number(total.usd[c], 2),
                              "elsewhereUsdMillion": number(gone.new_bill - gone.bill + total.usd[c], 4), "bestYearTonnes": number(best[c], 3)})
        unnamed = {"tonnes": number(total.tonnes[ind.NO_ORIGIN], 3), "usdMillion": number(total.usd[ind.NO_ORIGIN], 2)} if ind.NO_ORIGIN in total.index else None
        fuels.append({"id": fuel, "label": label, "revisableFrom": revisable_from(imports[imports.period.isin(window)]),
                      "suppliers": suppliers, "unspecified": unnamed})
    return {"source": "TradeStat", "window": span(window), "fuels": fuels}


def story_dependency() -> dict:
    """Imported share of each fuel by year. A year is provisional if MoSPI says so, or is too recent for MoSPI."""
    national = com.load("national_supply_annual")
    final = set(national[~national.provisional].financial_year) - set(national[national.provisional].financial_year)
    table = cross.yearly_dependency(cross.yearly_supply(com.load))
    years = [{"year": y, "provisional": y not in final, "crudeOil": number(r.crude_oil, 2), "naturalGas": number(r.natural_gas, 2),
              "coal": number(r.coal, 2)} for y, r in table.iterrows()]
    return {"source": "MoSPI, PPAC and Ministry of Coal", "unit": "% of supply that is imported", "years": years}


def too_dear(records: pd.DataFrame) -> list[dict]:
    """Suspect records whose value is far too high for their weight. They are in the bill, because it shows what was published."""
    d = records[records.suspect]
    price, highest = d.usd_million * 1e6 / d.quantity_tonnes, d.module.map(lambda m: PLAUSIBLE_USD_PER_TONNE[m][1])
    return [{"year": com.year_label(r.period, "Financial"), "country": r.country, "usdMillion": number(r.usd_million, 2)}
            for r in d[price > highest].itertuples()]


def story_bill(records: pd.DataFrame) -> dict:
    yearly, months = com.yearly_sum(cross.monthly_bills(records, list(cross.NAMES), "usd_million") / 1e3, "Financial")
    years = [{"year": y, "months": int(months[y]), "crudeOil": number(r.crude_oil, 3), "lng": number(r.natural_gas, 3), "coal": number(r.coal, 3)}
             for y, r in yearly.iterrows()]
    return {"source": "TradeStat", "unit": "US$ billion", "years": years, "doubtful": too_dear(records)}


def story_crude(records: pd.DataFrame) -> dict:
    named = ["Russia", "Iraq", "Saudi Arabia"]
    mix = com.supplier_mix(pick(records, "crude_oil"), "Financial", "quantity", named).loc[com.complete_years("Financial")]
    return {"source": "TradeStat", "unit": "% of crude oil imports, by weight", "years": list(mix.index),
            "countries": [{"country": c, "shares": numbers(mix[c], 2)} for c in [*named, "Other"]]}


def story_lng(records: pd.DataFrame) -> dict:
    """Shares over the twelve months up to each point, so that single cargoes don't make the lines jump."""
    monthly = pick(records, "lng").pivot_table(index="period", columns="country", values="quantity_tonnes", aggfunc="sum")
    rolling = monthly.reindex(cross.every_month()).fillna(0.0).rolling(12).sum().dropna()
    shares = rolling.div(rolling.sum(axis=1), axis=0) * 100
    return {"source": "TradeStat", "unit": "% of LNG imports, by weight, over the twelve months up to each month",
            "months": [str(p) for p in shares.index],
            "countries": [{"country": c, "shares": numbers(shares[c], 2)} for c in ("Qatar", "United States", "Oman")]}


def story(records: pd.DataFrame) -> dict:
    return {"dependency": story_dependency(), "bill": story_bill(records), "crudeShares": story_crude(records), "lngShares": story_lng(records)}


def real_fall(records: pd.DataFrame, fuel: str, country: str, start: str) -> dict:
    window = pd.period_range(start, periods=12, freq="M")
    imports = pick(records, fuel)
    table, right = scenario.replay(imports, window, country)
    sold = [imports[imports.period.isin(w) & imports.country.eq(country) & ~imports.suspect].quantity_tonnes.sum()
            for w in (com.earlier_window(window), window)]
    return {"fuel": fuel, "country": country, "before": span(com.earlier_window(window)), "after": span(window),
            "soldBeforeTonnes": number(sold[0], 3), "soldAfterTonnes": number(sold[1], 3), "rightPercent": number(right, 2),
            "suppliers": [{"country": c, "expectedTonnes": number(r.expected, 3), "actualTonnes": number(r.actual, 3)} for c, r in table.iterrows()]}


def part_year_mistake(records: pd.DataFrame) -> dict:
    """The old site compared 2017-18 with the three months held of 2016-17. The wrong figure is worked out again here."""
    years = com.by_year(records[records.module.eq("crude_oil") & records.country.eq("Russia")], "Financial")
    now, before = years.loc["2017-18"], years.loc["2016-17"]
    held = sum(com.year_label(p, "Financial") == "2016-17" for p in cross.every_month())
    return {"country": "Russia", "fuel": "crude_oil", "year": "2017-18", "monthsHeldInYearBefore": held,
            "tonnes": number(now.quantity, 3), "tonnesYearBefore": number(before.quantity, 3),
            "wrongChangePercent": number(ind.pct_change(now.quantity, before.quantity), 1)}


def south_african_coal(records: pd.DataFrame) -> dict:
    month = pd.Period("2021-01", "M")
    d = records[records.module.eq("coal") & records.category.eq("steam") & records.country.eq("South Africa")]
    g = d.groupby("period")[["quantity_tonnes", "usd_million"]].sum().reindex(pd.period_range(month - 3, month + 3, freq="M"))
    return {"country": "South Africa", "month": str(month), "months": [str(p) for p in g.index], "tonnes": numbers(g.quantity_tonnes, 3),
            "usdPerTonne": [number(ind.unit_value(u, q), 2) for u, q in zip(g.usd_million, g.quantity_tonnes)],
            "aboveCoalDirectoryMillionTonnes": KNOWN_SOURCE_ERRORS["non_coking", "2020-21"]}


def oil_sources(records: pd.DataFrame) -> dict:
    gap = com.source_gap(records[records.module.eq("crude_oil")], com.load("ppac_monthly"))
    yearly, months = com.yearly_sum(gap[["tradestat", "ppac", "gap"]], "Financial")
    return {"unit": "million tonnes of crude oil", "years": [{"year": y, "tradeStat": number(r.tradestat, 3), "ppac": number(r.ppac, 3), "gap": number(r.gap, 3)}
                                                               for y, r in yearly[months == 12].iterrows()]}


def proof(records: pd.DataFrame) -> dict:
    return {"source": "TradeStat", "realFalls": [real_fall(records, *f) for f in REAL_FALLS],
            "checks": {"partYear": part_year_mistake(records), "southAfricanCoal": south_african_coal(records), "oilSources": oil_sources(records)}}


def build() -> dict[str, dict]:
    """File name (without .json) -> contents."""
    records = cross.traded(com.load("imports_monthly"))
    return {"meta": meta(records), "what_if": what_if(records), "story": story(records), "proof": proof(records)}


def write(files: dict[str, dict], folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, contents in files.items():
        text = json.dumps(contents, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        (folder / f"{name}.json").write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"{name}.json  {len(text) / 1024:.0f} KB")


if __name__ == "__main__":
    write(build(), OUT)
