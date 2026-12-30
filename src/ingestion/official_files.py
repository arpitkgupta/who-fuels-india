"""Download PPAC, Ministry of Coal, World Bank, MoSPI and RBI files. Each run stores today's copy once.

Run: python -m src.ingestion.official_files              everything
     python -m src.ingestion.official_files mospi rbi    only these two
"""
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import quote, unquote, urljoin

import requests

from config import settings
from src.ingestion.fetch_log import save_raw

PPAC = "https://ppac.gov.in/"
PPAC_YEARS = ["2023-2024", "2024-2025", "2025-2026", "2026-2027"]  # all the site offers
# name: (module, endpoint, pageId, {report name: reportBy})
PPAC_REPORTS = {
    "petroleum_trade": ("crude_oil", "getImportExports", "14", {"quantity": "1", "inr_crore": "2", "usd_million": "3"}),
    "crude_production": ("crude_oil", "getProduction", "3", {"quantity": "1"}),
    "crude_processing": ("crude_oil", "getCrudeProcessingData", "41", {"quantity": "1"}),
    "gas_production": ("natural_gas", "getGasProduction", "170", {"quantity": "4"}),
    "gas_consumption": ("natural_gas", "getGasConsumption", "138", {"quantity": "4"}),
}
WORLD_BANK_PAGE = "https://www.worldbank.org/en/research/commodity-markets"
COAL = "https://coal.gov.in/"
COAL_FILES = {
    "coal_directory_2024-25_ch8_trade": COAL + "sites/default/files/2024-03/chap8180326.pdf",
    "coal_production_despatch_ten_years": COAL + "sites/default/files/2021-01/productiondata_tenyear.pdf",
    "production_and_supplies_page": COAL + "major-statistics/production-and-supplies",
}
COAL_LISTING_PAGES = 4  # ten monthly reports a page; reaches back to 2023
MOSPI_REPORT = ("energy_statistics_india_2026", "https://www.mospi.gov.in/uploads/publications_reports/"
                "publications_reports1776236408576_e41fac2e-cde2-4002-9055-aa42a4140c25_Energy_Statistics_India_2026_Final.pdf")
# The Coal Controller's full Coal Directory. Chapter 8 of it, on trade, is also held as a separate file.
COAL_DIRECTORY = ("coal_directory_of_india_2024-25_full",
                  "https://www.coalcontroller.gov.in/files/annual_coal_directories_document/28-11-2025a-stc.pdf")
# RBI Handbook, "Exchange Rate of the Indian Rupee (Monthly Average and end-Month Rates)": edition year -> page id.
# Each edition holds about 55 months; together they run from January 2017 to June 2026.
RBI_EDITIONS = {"2021": "20602", "2025": "23378", "2026": "24030"}
RBI = "https://rbi.org.in/Scripts/PublicationsView.aspx?id="
TODAY = f"{date.today():%Y%m%d}"


def _request(method: str, url: str, **kw) -> requests.Response:
    for attempt in range(4):
        try:
            r = requests.request(method, url, headers={"User-Agent": settings.USER_AGENT}, timeout=settings.TIMEOUT, **kw)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def _store(folder, stem: str, ext: str, source: str, url: str, method="GET", check=None, **kw) -> bytes:
    path = folder / f"{stem}__{TODAY}{ext}"
    if path.exists():
        return path.read_bytes()
    content = _request(method, url, **kw).content
    if check and not check(content):
        raise ValueError(f"{stem}: unexpected content from {url}")
    save_raw(path, content, source, url, "&".join(f"{k}={v}" for k, v in kw.get("data", {}).items()))
    return content


_is_pdf = lambda b: b[:4] == b"%PDF"
_is_excel = lambda b: b[:2] == b"PK" or b[:4] == b"\xd0\xcf\x11\xe0"


def ppac_report(name: str, year: str, measure: str) -> None:
    module, endpoint, page_id, measures = PPAC_REPORTS[name]
    folder = settings.RAW / module / "ppac"
    body = _store(folder, f"{name}_{year}_{measure}", ".json", "PPAC", f"{PPAC}AjaxController/{endpoint}", "POST",
                  check=lambda b: bool(json.loads(b)["result"]),
                  data={"financialYear": year, "reportBy": measures[measure], "pageId": page_id})
    if measure != "quantity":
        return
    result = json.loads(body)["result"]
    row = next(iter(result.values() if isinstance(result, dict) else result))
    link = row["file_name"]  # the workbook behind the table, kept for its unrounded figures
    original = unquote(link.rsplit("/", 1)[-1])
    _store(folder / "workbooks", f"{name}_{year}__{re.sub(r'[^\w.-]+', '_', original)}", "." + original.rsplit(".", 1)[-1],
           "PPAC", link.replace(original, quote(original)), check=_is_excel)


def ppac_lng_workbook() -> None:
    page = _request("GET", PPAC + "natural-gas/import").text
    links = set(re.findall(r'href="(https://ppac\.gov\.in/uploads/[^"]*LNG[^"]*\.xlsx?)"', page, re.I))
    if not links:
        raise ValueError("PPAC LNG page: no workbooks found")
    for link in links:
        kind = "lng_import_history" if "NG-H" in link else "lng_import_current"
        _store(settings.RAW / "natural_gas" / "ppac", kind, "." + link.rsplit(".", 1)[-1], "PPAC", link, check=_is_excel)


def world_bank() -> None:
    page = _request("GET", WORLD_BANK_PAGE).text
    link = re.search(r'https://[^"]*CMO-Historical-Data-Monthly\.xlsx', page).group(0)
    _store(settings.RAW / "prices" / "world_bank", "CMO-Historical-Data-Monthly", ".xlsx", "World Bank Pink Sheet", link, check=_is_excel)


def coal_file(name: str) -> None:
    url = COAL_FILES[name]
    pdf = url.endswith(".pdf")
    _store(settings.RAW / "coal" / "ministry_of_coal", name, ".pdf" if pdf else ".html", "Ministry of Coal", url,
           check=_is_pdf if pdf else None)


def coal_monthly() -> None:
    listing = "".join(_request("GET", f"{COAL}public-information/monthly-statistics-at-glance?page={p}").text
                      for p in range(COAL_LISTING_PAGES))
    links = sorted(set(re.findall(r'href="([^"]*/msg-[^"]*\.pdf)"', listing)))
    if not links:
        raise ValueError("no monthly coal PDFs found")
    for link in links:
        _store(settings.RAW / "coal" / "ministry_of_coal" / "monthly", link.rsplit("/", 1)[-1][:-4], ".pdf",
               "Ministry of Coal", urljoin(COAL, link), check=_is_pdf)


def mospi() -> None:
    name, url = MOSPI_REPORT
    _store(settings.RAW / "national" / "mospi", name, ".pdf", "MoSPI", url, check=_is_pdf)


def coal_controller() -> None:
    name, url = COAL_DIRECTORY
    _store(settings.RAW / "coal" / "coal_controller", name, ".pdf", "Coal Controller", url, check=_is_pdf)


def rbi(edition: str) -> None:
    """The web page, not the spreadsheet: RBI refuses automated spreadsheet downloads."""
    _store(settings.RAW / "prices" / "rbi", f"exchange_rate_handbook_{edition}", ".html", "RBI", RBI + RBI_EDITIONS[edition],
           check=lambda b: b"Monthly Average and end-Month Rates" in b)


def main(only: list[str]) -> int:
    new = {"mospi": [(mospi,)], "coal_controller": [(coal_controller,)], "rbi": [(rbi, e) for e in RBI_EDITIONS]}
    if unknown := set(only) - set(new):
        raise SystemExit(f"unknown source: {', '.join(sorted(unknown))}; choose from {', '.join(new)}")
    jobs = [j for name in only for j in new[name]] if only else _everything() + [j for jobs in new.values() for j in jobs]
    return _run(jobs)


def _everything() -> list[tuple]:
    jobs = [(ppac_report, n, y, m) for n, r in PPAC_REPORTS.items() for y in PPAC_YEARS for m in r[3]]
    jobs += [(ppac_lng_workbook,), (world_bank,), (coal_monthly,)] + [(coal_file, n) for n in COAL_FILES]
    return jobs


def _run(jobs: list[tuple]) -> int:
    failed = 0
    with ThreadPoolExecutor(3) as pool:
        for job, fut in [(j, pool.submit(*j)) for j in jobs]:
            try:
                fut.result()
            except Exception as e:
                failed += 1
                print("FAILED", job[0].__name__, *job[1:], "->", repr(e))
    print(f"{len(jobs) - failed}/{len(jobs)} jobs ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
