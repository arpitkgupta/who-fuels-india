"""Parse PPAC, Ministry of Coal, World Bank, MoSPI and RBI raw files into tidy tables."""
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
import pdfplumber
from bs4 import BeautifulSoup

from config import settings
from src.utilities.periods import fy_label, fy_month_to_calendar

MONTH_NAMES = "april may june july august september october november december january february march".split()
MONTH_NUM = {n: (i + 3) % 12 + 1 for i, n in enumerate(MONTH_NAMES)}


def newest(folder: Path, pattern: str) -> list[Path]:
    """Files matching the pattern, keeping only the latest dated copy of each."""
    best = {}
    for f in sorted(folder.glob(pattern)):
        best[f.name.rsplit("__", 1)[0]] = f
    return list(best.values())


def _text(v) -> str:
    return re.sub(r"<[^>]+>|\s+", " ", str(v or "")).strip()


def prorated_months(notes: str) -> set[tuple[int, int]]:
    """Months the publisher says are estimated by proration, e.g. "prorated for October 2026 to November 2026"."""
    sentence = next((p for p in re.split(r"(?<!Rs)\.\s|\*\*?", notes) if re.search("prorat", p, re.I)), "")
    names = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    found = [(int(y) + (2000 if len(y) == 2 else 0), names.index(m.lower()) + 1) for m, y in re.findall(
        r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*['\u2019]?\s*(\d{4}|\d{2})\b", sentence, re.I)]
    if len(found) == 2 and re.search(r"\bto\b", sentence):
        (y, m), end = found
        found = []
        while (y, m) <= end:
            found.append((y, m))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return set(found)


# (report, section or None, title pattern) -> (series, unit). Titles vary between years.
PPAC_SERIES = {
    "petroleum_trade": [(None, r"CRUDE OIL", "crude_import")],
    "crude_production": [(None, r"Total \( ?Crude oil \+ Condensate\)", "crude_production")],
    "crude_processing": [(None, r"GRAND TOTAL", "crude_processed")],
    "gas_production": [("gross", r"Total \(A\+B\).*", "gas_gross_production"), ("net", r"Total \(A\+B\).*", "gas_net_production")],
    "gas_consumption": [(None, r"LNG import\**", "lng_import"), (None, r"Total Consumption.*", "gas_consumption")],
}
PPAC_UNITS = {
    "petroleum_trade": {"quantity": "thousand tonnes", "usd_million": "US$ million", "inr_crore": "Rs crore"},
    "crude_production": {"quantity": "million tonnes"}, "crude_processing": {"quantity": "thousand tonnes"},
    "gas_production": {"quantity": "MMSCM"}, "gas_consumption": {"quantity": "MMSCM"},
}


def parse_ppac_json(path: Path) -> list[dict]:
    report, fy, measure = re.match(r"(.+)_(\d{4}-\d{4})_(quantity|usd_million|inr_crore)__", path.name).groups()
    result = json.loads(path.read_text(encoding="utf-8"))["result"]
    rows = list(result.values()) if isinstance(result, dict) else result
    notes = " ".join(_text(r["title"]) for r in rows)
    prorated = prorated_months(notes)
    provisional = bool(re.search(r"provisional", notes, re.I))
    section, out, found = "gross", [], set()
    for r in rows:
        title = _text(r["title"])
        if title.lower().startswith("net production") and report == "gas_production":
            section = "net"
        for want, pattern, series in PPAC_SERIES[report]:
            if (want and want != section) or series in found or not re.fullmatch(pattern, title, re.I):
                continue
            found.add(series)
            for name in MONTH_NAMES:
                value = _text(r[name]).replace(",", "")
                year, month = fy_month_to_calendar(int(fy[:4]), MONTH_NUM[name])
                if value == "":
                    continue
                out.append({"series": series, "measure": measure, "year": year, "month": month, "value": float(value),
                            "unit": PPAC_UNITS[report][measure], "provisional": provisional,
                            "prorated": (year, month) in prorated, "updated": _text(r["modified_date"]),
                            "source": "PPAC", "raw_file": path.relative_to(settings.ROOT).as_posix()})
    missing = {s for _, _, s in PPAC_SERIES[report]} - found
    if missing:
        raise ValueError(f"{path.name}: rows not found for {missing}")
    return out


def parse_lng_workbook(path: Path) -> list[dict]:
    """PPAC LNG import workbooks: one sheet per financial year, one row per measure."""
    units = {"MMT": "million tonnes", "MMSCM": "MMSCM", "Million USD": "US$ million", "Rs Crore": "Rs crore"}
    names = {"MMT": "quantity", "MMSCM": "volume", "Million USD": "usd_million", "Rs Crore": "inr_crore"}
    out = []
    for sheet, df in pd.read_excel(path, sheet_name=None, header=None).items():
        cells = " ".join(str(v) for v in df.to_numpy().ravel() if isinstance(v, str))
        fy = re.search(r"Financial Year\s+(\d{4})-(\d{2,4})\s*\(A", cells)
        header = df.index[df.iloc[:, 0].astype(str).str.strip().eq("Month")]
        if not fy or header.empty:
            continue  # the annual summary sheet
        prorated = prorated_months(cells)
        columns = {c: str(v).strip().lower() for c, v in df.loc[header[0]].items()}
        seen = set()
        for _, row in df.loc[header[0] + 1:].iterrows():
            m = re.search(r"in (MMT|MMSCM|Million USD|Rs Crore)", str(row.iloc[0]))
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            for col, name in columns.items():
                if name in MONTH_NUM and pd.notna(row[col]):
                    year, month = fy_month_to_calendar(int(fy.group(1)), MONTH_NUM[name])
                    out.append({"series": "lng_import_dgcis", "measure": names[m.group(1)], "year": year, "month": month,
                                "value": float(row[col]), "unit": units[m.group(1)], "provisional": "rovisional" in cells,
                                "prorated": (year, month) in prorated, "updated": "", "source": "PPAC (DGCIS)",
                                "raw_file": path.relative_to(settings.ROOT).as_posix() + "#" + str(sheet)})
    return out


def ppac_monthly() -> pd.DataFrame:
    rows = []
    for module in ("crude_oil", "natural_gas"):
        for f in newest(settings.RAW / module / "ppac", "*.json"):
            rows += parse_ppac_json(f)
    for f in newest(settings.RAW / "natural_gas" / "ppac", "lng_import_*"):
        rows += parse_lng_workbook(f)
    df = pd.DataFrame(rows)
    df.insert(4, "financial_year", [fy_label(y, m) for y, m in zip(df.year, df.month)])
    return df.sort_values(["series", "measure", "year", "month"], ignore_index=True)


def world_bank_prices() -> pd.DataFrame:
    path = newest(settings.RAW / "prices" / "world_bank", "CMO-*")[0]
    df = pd.read_excel(path, sheet_name="Monthly Prices", header=None)
    head = df.index[df.apply(lambda r: r.astype(str).str.strip().eq("Crude oil, Brent").any(), axis=1)][0]
    keep = {"Crude oil, Brent": "brent", "Crude oil, WTI": "wti", "Crude oil, Dubai": "dubai",
            "Liquefied natural gas, Japan": "lng_japan", "Natural gas, US": "gas_henry_hub",
            "Natural gas, Europe": "gas_europe", "Coal, Australian": "coal_australia",
            "Coal, South African": "coal_south_africa"}
    names = df.loc[head].astype(str).str.replace("*", "").str.strip()
    missing = set(keep) - set(names)
    if missing:
        raise ValueError(f"World Bank series not found: {sorted(missing)}")
    out = []
    for col, name in names.items():
        if name not in keep:
            continue
        unit = str(df.at[head + 1, col]).strip("() ")
        for period, value in zip(df.iloc[head + 2:, 0], df.iloc[head + 2:][col]):
            m = re.fullmatch(r"(\d{4})M(\d{2})", str(period).strip())
            if m and isinstance(value, (int, float)) and pd.notna(value):
                out.append({"series": keep[name], "name": name, "year": int(m[1]), "month": int(m[2]),
                            "price": float(value), "unit": unit})
    return pd.DataFrame(out).assign(source="World Bank Pink Sheet")


def ministry_import_table() -> pd.DataFrame:
    """Coal imports by financial year from the Ministry web page. Part years are marked."""
    path = newest(settings.RAW / "coal" / "ministry_of_coal", "production_and_supplies_page*")[0]
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")
    names = {"Coking Coal": "coking", "Non-Coking Coal": "non_coking", "Total Coal Import": "total_coal"}
    out, years = [], []
    for tr in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
        if cells and cells[0] == "Coal" and re.match(r"\d{4}-\d{2}", cells[1]):
            years = cells[1:]
        elif years and cells and cells[0] in names:
            out += [{"financial_year": y.strip("*"), "category": names[cells[0]], "measure": "quantity_mt", "value": float(v),
                     "part_year": "*" in y} for y, v in zip(years, cells[1:]) if v]
    if not out:
        raise ValueError("Ministry of Coal import table not found")
    return pd.DataFrame(out)


def _pdf_text(path: Path, pages: slice = slice(None)) -> list[str]:
    with pdfplumber.open(path) as pdf:
        return [p.extract_text() or "" for p in pdf.pages[pages]]


def _numbers(text: str) -> list[float]:
    return [float(n.replace(",", "")) for n in re.findall(r"-?\d[\d,]*\.?\d*", text)]


COAL_COLUMNS = [(c, m) for c in ("coking", "non_coking", "total_coal", "coke_products")
                for m in ("quantity_mt", "inr_million", "usd_million")]


def coal_directory() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Annual (ten years) and monthly (2024-25) coal import control totals."""
    path = newest(settings.RAW / "coal" / "ministry_of_coal", "coal_directory_*")[0]
    text = _pdf_text(path)
    annual = []
    for line in text[0].splitlines():
        m = re.match(r"(\d{4}-\d{2}) (.+)", line)
        if m and len(v := _numbers(m[2])) == 12:
            annual += [{"financial_year": m[1], "category": c, "measure": k, "value": x} for (c, k), x in zip(COAL_COLUMNS, v)]
    monthly, pending = [], None
    page = next(t for t in text if "Table 8.7" in t)
    for line in page.splitlines():
        if line.startswith("Quantity "):
            pending = _numbers(line)
        elif pending and line.strip().lower() in MONTH_NUM:
            year, month = fy_month_to_calendar(2024, MONTH_NUM[line.strip().lower()])
            monthly += [{"year": year, "month": month, "category": c, "measure": k, "value": x} for (c, k), x in zip(COAL_COLUMNS, pending)]
            pending = None
    a, b = pd.DataFrame(annual), pd.DataFrame(monthly)
    if a.financial_year.nunique() != 10 or len(b) != 144:
        raise ValueError("Coal Directory chapter 8 layout changed")
    return a, b


def coal_supply_annual() -> pd.DataFrame:
    path = newest(settings.RAW / "coal" / "ministry_of_coal", "coal_production_despatch*")[0]
    out, series, years = [], None, []
    for line in _pdf_text(path)[0].splitlines():
        if m := re.match(r"Company Wise (Production|Despatch) of Raw Coal during", line):
            series = m[1].lower()
        elif line.startswith("Year "):
            years = re.findall(r"\d{4}-\d{2}", line)
        elif line.startswith("Total ") and series:
            values = _numbers(line)
            if len(values) != len(years):
                raise ValueError("coal ten-year table layout changed")
            out += [{"financial_year": y, "series": f"coal_{series}", "value": v, "unit": "million tonnes"} for y, v in zip(years, values)]
            series = None
    return pd.DataFrame(out).assign(source="Ministry of Coal", raw_file=path.relative_to(settings.ROOT).as_posix())


def _coal_totals(line: str) -> tuple[float, float, float, float] | None:
    """(this month, same month a year earlier, year to date, that a year earlier) from a report's total row."""
    v = _numbers(line.replace("\u25bc", " ").replace("\u25b2", " "))
    if len(v) == 10:  # March 2024 also prints yearly targets
        return v[1], v[3], v[6], v[8]
    if len(v) in (7, 8):  # target, actual, achievement, a year earlier, growth, to date, that a year earlier, growth
        return v[1], v[-5], v[-3], v[-2]
    if len(v) == 6:  # despatch by sector: no targets
        return v[0], v[1], v[3], v[4]
    return None


def _coal_report(path: Path) -> list[dict]:
    """Production and despatch, this year and last, from one monthly PDF. A series is left out if not recognised."""
    pages = _pdf_text(path, slice(0, 6))
    text = "\n".join(pages[:3])
    when = re.search(r"Statistics for\s*([A-Za-z]{3})[a-z]*\s*['\u2019]?\s*(20\d{2})", text)
    if not when:
        return []
    month = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(when[1].lower()) + 1
    year = int(when[2])
    raw = path.relative_to(settings.ROOT).as_posix()
    found = {}
    # The production table is the first with a Grand Total; stop where despatch begins.
    if total := re.search(r"Grand Total([^\n]*)", re.split(r"Coal (?:Dispatch|Despatch|Offtake)", text)[0]):
        found["coal_production"] = _coal_totals(total[1])
    # Despatch by company, or if its total is an image, the total of despatch by sector.
    by_company = [t for t in pages if re.match(r"\s*Coal (?:Dispatch|Despatch|Offtake)\s*\n", t)]
    by_sector = [t for t in pages if re.match(r"\s*Coal (?:Dispatch|Despatch) to Different Sectors", t)]
    for page, label in [(t, r"(?m)^Grand Total([^\n]*)") for t in by_company] + [(t, r"(?m)^Total([^\n]*)") for t in by_sector]:
        if (total := re.search(label, page)) and (values := _coal_totals(total[1])):
            found["coal_despatch"] = values
            break
    return [{"year": y, "month": month, "value": value, "ytd": ytd, "reported_in": year * 100 + month, "raw_file": raw, "series": series}
            for series, v in found.items() if v for y, value, ytd in ((year, v[0], v[2]), (year - 1, v[1], v[3]))]


def coal_monthly_reports(workers: int = 4) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """All-India raw coal production and despatch from the monthly PDFs (provisional).

    Each report prints this year's month and the same month a year earlier; the later report's
    figure wins. Returns both tables and the reports in which either was not found.
    """
    paths = newest(settings.RAW / "coal" / "ministry_of_coal" / "monthly", "*.pdf")
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(_coal_report, paths))
    skipped = [p.name for p, r in zip(paths, results) if len(r) != 4]
    df = pd.DataFrame([row for r in results for row in r])
    df = df.sort_values("reported_in").drop_duplicates(["series", "year", "month"], keep="last")
    df = df.sort_values(["year", "month"], ignore_index=True).assign(unit="million tonnes", provisional=True, source="Ministry of Coal")
    production, despatch = (df[df.series.eq(f"coal_{s}")].reset_index(drop=True) for s in ("production", "despatch"))
    return production, despatch, skipped


# Coal Directory 2024-25, chapters 3 to 5: heading -> (numbers on each year's row, {series: position}).
DIRECTORY_TABLES = {
    r"Table 3\.2 : Production of Different type of Raw Coal": (14, {"production_metallurgical": 0, "production_coking": 6, "production_non_coking": 9, "production_total": 12}),
    r"Table 4\.2 : Despatch of Different Types of Raw Coal": (14, {"despatch_metallurgical": 0, "despatch_coking": 6, "despatch_non_coking": 9, "despatch_total": 12}),
    r"Table 5\.1 : Pit-Head Closing Stock of Raw Coal and Lignite": (8, {"pithead_stock": 0}),
}
DIRECTORY_PAGES = (75, 111, 152)  # where the 2024-25 edition has them, from 0


def coal_directory_annual() -> pd.DataFrame:
    """Production and despatch by coal type, and pithead stock, by financial year, from the Coal Controller."""
    path = newest(settings.RAW / "coal" / "coal_controller", "coal_directory_of_india_*")[-1]
    raw, out = path.relative_to(settings.ROOT).as_posix(), []
    with pdfplumber.open(path) as pdf:
        for number, (heading, (width, columns)) in zip(DIRECTORY_PAGES, DIRECTORY_TABLES.items()):
            text = pdf.pages[number].extract_text() or ""
            if not re.search(heading, text):
                raise ValueError(f"Coal Directory page {number + 1} does not hold {heading}")
            rows = {m[1]: v for m in re.finditer(r"(?m)^(\d{4}-\d{2}) (\d.*)$", text) if len(v := _numbers(re.sub("[\u25b2\u25bc]", " ", m[2]))) == width}
            if len(rows) != 10:
                raise ValueError(f"Coal Directory layout changed: {heading}")
            table = re.search(r"\d\.\d", heading.replace("\\", ""))[0]
            out += [{"series": s, "financial_year": y, "value": v[k], "unit": "million tonnes", "source_table": f"Table {table}",
                     "source": "Coal Directory of India 2024-25", "raw_file": raw} for s, k in columns.items() for y, v in rows.items()]
    return pd.DataFrame(out)


# MoSPI "Energy Statistics India": series -> (table heading, numbers on each year's row, position of the value).
# Table 5.1 of the 2026 edition repeats the 2021-22 crude figure for 2022-23, so Table 5.3 is used.
MOSPI_SERIES = {
    "crude_production": (r"Table 3\.1\s*:", 5, 2),
    "crude_net_imports": (r"Table 5\.3\s*:", 9, 1),
    "crude_processed": (r"Table 6\.1\s*:", 5, 2),
    "gas_gross_production": (r"Table 3\.5\s*:", 6, 0),
    "gas_net_production": (r"Table 3\.5\s*:", 6, 4),  # gross less flared gas and losses, as PPAC's net production
    "gas_net_imports": (r"Table 5\.3\s*:", 9, 7),
    "coal_consumption_mospi": (r"Table 6\.1\s*:", 5, 0),  # despatch plus imports, not coal burned: see docs/methodology.md
    "coal_imports": (r"Table 5\.2\s*:", 10, 1),
    "coal_exports": (r"Table 5\.2\s*:", 10, 2),
    "coal_stock_change": (r"Table 5\.2\s*:", 10, 3),
    "coal_availability": (r"Table 5\.2\s*:", 10, 4),
}
MOSPI_PAGES = (62, 66, 83, 84, 94)  # where the 2026 edition has them, from 0; other pages are searched only if these fail


def _mospi_rows(page: str, heading: str, width: int) -> dict[str, tuple[list[float], bool]]:
    """Year rows of one table: year -> (values, provisional). Stops at the next table on the page."""
    body = re.split(heading, page, maxsplit=1)[1]
    body = re.split(r"\nTable \d", body, maxsplit=1)[0]
    out = {}
    for line in body.splitlines():
        m = re.match(r"(\d{4}-\d{2})(\(P\))?\s+(-?\d.*)", line)  # not the growth row, "2023-24 over -2.22 ..."
        if m and len(v := _numbers(m[3])) == width:
            out[m[1]] = (v, bool(m[2]))
    return out


def national_supply_annual() -> pd.DataFrame:
    """Crude oil, natural gas and coal supply by financial year, from MoSPI."""
    path = newest(settings.RAW / "national" / "mospi", "energy_statistics_india_*")[-1]
    raw, out, found = path.relative_to(settings.ROOT).as_posix(), [], {}
    with pdfplumber.open(path) as pdf:
        for number in (*MOSPI_PAGES, *(n for n in range(len(pdf.pages)) if n not in MOSPI_PAGES)):
            if len(found) == len(MOSPI_SERIES):
                break
            page = pdf.pages[number]
            text = page.extract_text() or ""
            for series, (heading, width, position) in MOSPI_SERIES.items():
                if series not in found and re.search(r"(?m)^" + heading, text) and (rows := _mospi_rows(text, heading, width)):
                    found[series] = rows
                    table = re.search(r"\d\.\d", heading.replace("\\", ""))[0]
                    module, unit = {"gas": ("natural_gas", "billion cubic metres"), "coal": ("coal", "million tonnes")}.get(series.split("_")[0], ("crude_oil", "million tonnes"))
                    out += [{"module": module, "series": series, "financial_year": y, "value": v[position], "unit": unit,
                             "provisional": p, "source_table": f"Table {table}", "source": "MoSPI Energy Statistics India 2026", "raw_file": raw}
                            for y, (v, p) in rows.items()]
            page.close()
    if set(found) != set(MOSPI_SERIES) or any(len(r) != 10 for r in found.values()):
        raise ValueError(f"MoSPI table layout changed: {({k: len(v) for k, v in found.items()})}")
    return pd.DataFrame(out).sort_values(["module", "series", "financial_year"], ignore_index=True)


ENERGY_BALANCE_PAGES = (*range(193, 201), 115, 119)  # one year each, 2015-16 to 2024-25, in the 2026 edition, from 0
ENERGY_BALANCE_ROWS = {"Production": "production", "Imports": "imports", "Exports": "exports", "Stock changes": "stock_change", "Total primary energy supply": "primary_supply"}


def energy_balance_annual() -> pd.DataFrame:
    """MoSPI's energy balance for crude oil, natural gas and coal, by financial year, in thousand tonnes of oil equivalent.

    Signs are as printed: exports are negative, and a stock change is negative when stocks rise.
    """
    path = newest(settings.RAW / "national" / "mospi", "energy_statistics_india_*")[-1]
    raw, out = path.relative_to(settings.ROOT).as_posix(), []
    with pdfplumber.open(path) as pdf:
        for number in ENERGY_BALANCE_PAGES:
            text = pdf.pages[number].extract_text() or ""
            head = re.search(r"(Table[- ]?\s?[\w.]+)\s*:\s*Energy Balance of India for (\d{4}-\d{2})\s*\(\s*(\w+)", text)
            if not head or "All figures in KToE" not in text or not re.search(r"Coal Lignite Crude Oil Oil Products Natural Gas", text):
                raise ValueError(f"MoSPI energy balance not found on page {number + 1}")
            for label, flow in ENERGY_BALANCE_ROWS.items():
                row = re.search(rf"(?m)^{label} (-?\d.*)$", text)
                v = _numbers(row[1]) if row else []
                if len(v) != 10 or abs(sum(v[:9]) - v[9]) > 5:  # nine sources and their total, each rounded
                    raise ValueError(f"MoSPI energy balance layout changed: page {number + 1}, {label}")
                out += [{"module": m, "flow": flow, "financial_year": head[2], "value": v[k], "unit": "thousand tonnes of oil equivalent", "provisional": head[3] == "P",
                         "source_table": ("Annexure IV, " if "Annexure" in text else "") + re.sub(r"[- ]+", " ", head[1]), "source": "MoSPI Energy Statistics India 2026", "raw_file": raw}
                        for m, k in {"coal": 0, "crude_oil": 2, "natural_gas": 4}.items()]
            pdf.pages[number].close()
    return pd.DataFrame(out).sort_values(["module", "flow", "financial_year"], ignore_index=True)


def rbi_exchange_rate() -> pd.DataFrame:
    """RBI's monthly average rupees per US dollar. Where editions overlap, the latest edition is used."""
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    out = []
    for path in newest(settings.RAW / "prices" / "rbi", "exchange_rate_handbook_*"):
        edition = int(re.search(r"handbook_(\d{4})", path.name)[1])
        soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()
        text, year, before = re.sub(r"\s+", " ", soup.get_text(" ")), None, len(out)
        # A year heads its first month; each month has ten rates: average and month-end for SDR, US$, pound, yen, euro.
        for m in re.finditer(r"\b(20\d\d)\b(?= (?:%s)\b)|\b(%s)[a-z]* ((?:\d+\.\d+ ?){10})" % ("|".join(names), "|".join(names)), text):
            if m[1]:
                year = int(m[1])
            elif year:
                out.append({"year": year, "month": names.index(m[2]) + 1, "inr_per_usd": float(m[3].split()[2]), "edition": edition,
                            "source": "RBI Handbook of Statistics on Indian Economy", "raw_file": path.relative_to(settings.ROOT).as_posix()})
        if len(out) - before < 50:
            raise ValueError(f"RBI table layout changed: {path.name}")
    return (pd.DataFrame(out).sort_values("edition").drop_duplicates(["year", "month"], keep="last")
            .sort_values(["year", "month"], ignore_index=True))
