"""The site's files, checked against an independent calculation."""
import collections
import json

import pytest

import recalc as rc
from src import export_web

FILES = export_web.build()
PARTS = {"crude_oil": ("crude_oil", None), "lng": ("natural_gas", None), "coking_coal": ("coal", True), "other_coal": ("coal", False)}
LATEST = list(rc.LATEST)


def rows(fuel, window=None):
    module, coking = PARTS[fuel]
    return [r for r in rc.rows(module, window) if coking is None or (r["category"] == "coking") == coking]


def year(label):
    return int(label[:4])


def test_files_on_disk_are_up_to_date():
    """If this fails, run python -m src.export_web and commit what it writes."""
    for name, contents in FILES.items():
        saved = json.loads((export_web.OUT / f"{name}.json").read_text(encoding="utf-8"))
        assert saved == contents, name


def test_meta_counts():
    assert FILES["meta"] == {"months": {"from": "2017-01", "to": "2026-10", "count": rc.LAST - rc.FIRST + 1},
                             "importRecords": len(rc.ROWS), "sourceFiles": len(rc.read("source_files"))}


@pytest.mark.parametrize("fuel", FILES["what_if"]["fuels"], ids=lambda f: f["id"])
def test_what_if_suppliers(fuel):
    good = [r for r in rows(fuel["id"], LATEST) if not r["suspect"]]
    expected = rc.by_country(good, "q")
    expected.pop("Unspecified", None)
    tonnes = {s["country"]: sum(t or 0 for t in s["tonnes"]) for s in fuel["suppliers"]}
    assert tonnes == pytest.approx(expected)
    assert list(tonnes.values()) == sorted(tonnes.values(), reverse=True)

    cells = collections.defaultdict(lambda: [0.0, 0.0])
    for r in good:
        cells[r["country"], r["p"]][0] += r["q"]
        cells[r["country"], r["p"]][1] += r["u"]
    history = [r for r in rows(fuel["id"]) if not r["suspect"]]
    for s in fuel["suppliers"]:
        for i, p in enumerate(LATEST):
            if (s["country"], p) in cells:
                assert [s["tonnes"][i], s["usdMillion"][i]] == pytest.approx(cells[s["country"], p], abs=1e-3)
            else:
                assert s["tonnes"][i] is None and s["usdMillion"][i] is None  # missing is not zero
        by_month = collections.Counter()
        for r in history:
            if r["country"] == s["country"]:
                by_month[r["p"]] += r["q"]
        best = max(sum(by_month[p] for p in range(end - 11, end + 1)) for end in range(rc.FIRST + 11, rc.LAST + 1))
        assert s["bestYearTonnes"] == pytest.approx(best)


def test_story_dependency_in_the_latest_year():
    latest = FILES["story"]["dependency"]["years"][-1]
    window = range(2025 * 12 + 3, 2025 * 12 + 15)
    assert latest["year"] == "2025-26" and latest["provisional"]
    assert latest["crudeOil"] == pytest.approx(rc.dependency("crude_oil", window), abs=0.01)
    assert latest["naturalGas"] == pytest.approx(rc.dependency("natural_gas", window), abs=0.01)


def test_story_bills_and_part_years():
    years = FILES["story"]["bill"]["years"]
    assert [y["year"] for y in years if y["months"] < 12] == ["2016-17", "2026-27"]
    for y in years:
        for key, module in (("crudeOil", "crude_oil"), ("lng", "natural_gas"), ("coal", "coal")):
            assert y[key] == pytest.approx(rc.total([r for r in rc.rows(module) if rc.fy(r["p"]) == year(y["year"])], "u") / 1000, abs=1e-3)


def test_story_shares():
    crude = FILES["story"]["crudeShares"]
    for i, y in enumerate(crude["years"]):
        q = rc.by_country([r for r in rc.rows("crude_oil") if rc.fy(r["p"]) == year(y)], "q")
        for c in crude["countries"][:3]:
            assert c["shares"][i] == pytest.approx(q[c["country"]] / sum(q.values()) * 100, abs=0.01)
        assert sum(c["shares"][i] for c in crude["countries"]) == pytest.approx(100, abs=0.05)
    lng = FILES["story"]["lngShares"]
    assert (lng["months"][0], lng["months"][-1]) == ("2017-12", "2026-10")
    for back in (0, 12):
        q = rc.by_country(rc.rows("natural_gas", [p - back for p in LATEST]), "q")
        for c in lng["countries"]:
            assert c["shares"][-1 - back] == pytest.approx(q[c["country"]] / sum(q.values()) * 100, abs=0.01)


def test_real_falls():
    """What each supplier really added, and the score, from the rule as written in docs/data.md."""
    for fall in FILES["proof"]["realFalls"]:
        start = int(fall["after"]["from"][:4]) * 12 + int(fall["after"]["from"][5:]) - 1
        before, after = (rc.by_country([r for r in rows(fall["fuel"], range(s, s + 12)) if not r["suspect"]], "q") for s in (start - 12, start))
        lost = before.pop(fall["country"]) - after.pop(fall["country"], 0)
        for q in (before, after):
            q.pop("Unspecified", None)
        assert lost == pytest.approx(fall["soldBeforeTonnes"] - fall["soldAfterTonnes"])
        right = 0
        for s in fall["suppliers"]:
            c = s["country"]
            expected, actual = before.get(c, 0) / sum(before.values()) * lost, after.get(c, 0) - before.get(c, 0)
            assert (s["expectedTonnes"], s["actualTonnes"]) == pytest.approx((expected, actual), abs=0.01)
            right += max(0, min(expected, actual))
        assert fall["rightPercent"] == pytest.approx(right / lost * 100, abs=0.01)


def test_checks_that_caught_something():
    checks = FILES["proof"]["checks"]
    russia = lambda y: rc.total([r for r in rc.rows("crude_oil", country="Russia") if rc.fy(r["p"]) == y], "q")
    assert checks["partYear"]["wrongChangePercent"] == pytest.approx(rc.growth(russia(2017), russia(2016)), abs=0.1)
    assert checks["partYear"]["monthsHeldInYearBefore"] == 3
    coal = checks["southAfricanCoal"]
    odd = rc.rows("coal", [2021 * 12], country="South Africa", category="steam")
    i = coal["months"].index("2021-01")
    assert coal["tonnes"][i] == rc.total(odd, "q")
    assert coal["usdPerTonne"][i] == pytest.approx(rc.total(odd, "u") * 1e6 / rc.total(odd, "q"), abs=0.01)
    for y in checks["oilSources"]["years"]:
        months = range(year(y["year"]) * 12 + 3, year(y["year"]) * 12 + 15)
        assert y["tradeStat"] == pytest.approx(rc.total(rc.rows("crude_oil", months), "q") / 1e6, abs=1e-3)
        assert y["ppac"] == pytest.approx(rc.window_sum(rc.PPAC["crude_import", "quantity"], months) / 1000, abs=1e-3)


def test_table_holds_every_record():
    expected = collections.defaultdict(lambda: [0.0, 0.0, False])
    for fuel in PARTS:
        for r in rows(fuel):
            cell = expected[fuel, r["country"], rc.fy(r["p"])]
            cell[0] += r["q"]
            cell[1] += r["u"]
            cell[2] |= r["suspect"]
    shown = {(f, c, year(y)): [q, u, s] for f, c, y, q, u, s in FILES["table"]["rows"]}
    assert shown.keys() == expected.keys()
    for key, (q, u, s) in shown.items():
        assert [q, u] == pytest.approx(expected[key][:2], abs=0.006) and s == expected[key][2]
