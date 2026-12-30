"""Parse TradeStat MEIDB 'commodity wise all countries' import pages."""
import re

from bs4 import BeautifulSoup

MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
_MEASURE_TEXT = {"US $ Million": "usd_million", "Quantity": "quantity", "Crore": "inr_crore"}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def _number(text: str) -> float | None:
    text = text.replace(",", "").strip()
    return None if text in ("", "-") else float(text)


def parse_page(html: str) -> dict | None:
    """Return the page's metadata and rows, or None if it reports no records.

    Raises ValueError when the page is neither a result nor the empty form.
    """
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    text = _clean(soup.get_text(" "))
    if table is None:
        if "Commodity wise all Countries" in text and 'name="cwacimHSCODE"' in html:
            return None
        raise ValueError("unrecognised page")
    code = re.search(r"Commodity:\s*(\d{8})\s*(.*?)\s*Unit:\s*(\w+)", text)
    values = re.search(r"Values in (.{1,20}?)\s*\|\|", text)
    dated = re.search(r"Report Dated:\s*(\d{1,2} \w{3} \d{4})", text)
    if not (code and values):
        raise ValueError("page metadata not found")
    measure = next((v for k, v in _MEASURE_TEXT.items() if k in values.group(1)), None)
    if measure is None:
        raise ValueError(f"unknown measure {values.group(1)!r}")

    rows = [[_clean(c.get_text(" ")) for c in tr.find_all(["td", "th"])] for tr in table.find_all("tr")]
    header = rows[0]
    periods = []
    for col in (2, 3):
        m = re.fullmatch(r"([A-Z][a-z]{2})-(\d{4}) ?(?:\((\w+)\))?", header[col])
        if not m:
            raise ValueError(f"unexpected header {header[col]!r}")
        periods.append((int(m.group(2)), MONTHS[m.group(1)], m.group(3) or ""))
    out, total = [], None
    for r in rows[1:]:
        if len(r) != 8:
            raise ValueError(f"unexpected row {r!r}")
        values_ = [_number(r[i]) for i in (2, 3, 5, 6)]
        if r[1] == "Total" or (r[0] == "" and "Total" in r):
            total = values_
        else:
            out.append((r[1], values_))
    if total is None:
        raise ValueError("no total row")
    return {
        "hs_code": code.group(1), "description": code.group(2), "unit_label": code.group(3),
        "measure": measure, "report_date": dated.group(1) if dated else "",
        "periods": periods, "rows": out, "total": total,
    }
