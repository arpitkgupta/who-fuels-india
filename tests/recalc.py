"""Recalculates figures from the processed CSV files with plain Python.

Deliberately uses none of the code in src/, so a mistake there cannot hide here.
Months are counted as year * 12 + month - 1.
"""
import collections
import csv
import math

import pytest

from config import settings

if not (settings.PROCESSED / "imports_monthly.csv").exists():  # the public repository leaves the tables out
    pytest.skip("the government tables are not in this copy", allow_module_level=True)

NAN = math.nan
FIRST, LAST = 2017 * 12, 2026 * 12 + 9  # January 2017 to October 2026
LATEST = list(range(LAST - 11, LAST + 1))
FUELS = {"crude_oil": 7.33, "natural_gas": 52.0, "coal": 1.0}  # units per tonne for prices


def read(name):
    with open(settings.PROCESSED / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def index(r):
    return int(r["year"]) * 12 + int(r["month"]) - 1


ROWS = [{"p": index(r), "module": r["module"], "category": r["category"], "country": r["country"], "suspect": r["suspect"] == "True",
         "q": float(r["quantity_tonnes"] or 0), "u": float(r["usd_million"] or 0), "i": float(r["inr_crore"] or 0)}
        for r in read("imports_monthly") if r["category"] != "gaseous"]
PPAC = collections.defaultdict(dict)
for _r in read("ppac_monthly"):
    PPAC[_r["series"], _r["measure"]][index(_r)] = float(_r["value"])
COAL_OUTPUT = {index(r): float(r["value"]) for r in read("coal_production_monthly")}


def rows(module=None, window=None, **match):
    w = None if window is None else set(window)
    return [r for r in ROWS if (module is None or r["module"] == module) and (w is None or r["p"] in w) and all(r[k] == v for k, v in match.items())]


def total(records, key):
    return sum(r[key] for r in records)


def by_country(records, key):
    c = collections.defaultdict(float)
    for r in records:
        c[r["country"]] += r[key]
    return {k: v for k, v in c.items() if v > 0}


def fy(p):
    return (p - 3) // 12


def price(records):
    good = [r for r in records if not r["suspect"]]
    q = total(good, "q")
    return total(good, "u") * 1e6 / q if q else NAN


def hhi(records, key="q"):
    c = by_country(records, key)
    t = sum(c.values())
    return sum((v / t * 100) ** 2 for k, v in c.items() if k != "Unspecified") if t else NAN


def window_sum(series, window):
    return sum(series[p] for p in window) if all(p in series for p in window) else NAN


def dependency(module, window):
    if module == "crude_oil":
        imports, output = window_sum(PPAC["crude_import", "quantity"], window) / 1000, window_sum(PPAC["crude_production", "quantity"], window)
    elif module == "natural_gas":
        imports, output = window_sum(PPAC["lng_import", "quantity"], window), window_sum(PPAC["gas_net_production", "quantity"], window)
    else:
        imports, output = total(rows("coal", window), "q") / 1e6, window_sum(COAL_OUTPUT, window)
    return imports / (imports + output) * 100


def growth(now, before):
    return (now / before - 1) * 100 if before > 0 else NAN


def close(shown, expected, tolerance=1e-6):
    shown, expected = list(shown), list(expected)
    return len(shown) == len(expected) and all(
        (a != a and b != b) or abs(a - b) <= tolerance * max(1, abs(b)) for a, b in zip(shown, expected))
