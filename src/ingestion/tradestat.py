"""Download monthly country-wise imports from TradeStat (MEIDB). Resumable.

Run: python -m src.ingestion.tradestat
"""
import gzip
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date

import requests

from config import settings
from config.commodity_config import HS_CODES, MEASURES
from src.cleaning.tradestat_parser import parse_page
from src.ingestion.fetch_log import latest, save_raw

URL = "https://tradestat.commerce.gov.in/meidb/commodity_wise_all_countries_import"
_local = threading.local()


def _session(renew: bool = False):
    if renew or not hasattr(_local, "session"):
        s = requests.Session()
        s.headers["User-Agent"] = settings.USER_AGENT
        r = s.get(URL, timeout=settings.TIMEOUT)
        r.raise_for_status()
        _local.session = s
        _local.token = re.search(r'name="_token" value="([^"]+)', r.text).group(1)
    return _local.session, _local.token


def folder(hs: str):
    return settings.RAW / HS_CODES[hs].module / "tradestat" / hs


def stem(hs: str, year: int, month: int, measure: str) -> str:
    return f"{hs}_{year}-{month:02d}_{measure}"


def _check(html: str, hs: str, year: int, month: int, measure: str) -> str:
    page = parse_page(html)
    if page is None:
        return "no_records"
    got = (page["hs_code"], page["measure"], page["periods"][1][:2])
    if got != (hs, measure, (year, month)):
        raise ValueError(f"response is for {got}")
    return "ok"


def fetch(hs: str, year: int, month: int, measure: str) -> str:
    """Fetch one page unless already stored. An empty result is confirmed by a second request."""
    name = stem(hs, year, month, measure)
    if latest(folder(hs), name):
        return "cached"
    data = {"cwacimHSCODE": hs, "cwacimMonth": month, "cwacimYear": year,
            "cwacimReportVal": MEASURES[measure], "cwacimReportYear": 1}
    empties, error = 0, None
    for attempt in range(4):
        try:
            s, token = _session(renew=attempt > 0)
            r = s.post(URL, data={"_token": token, **data}, timeout=settings.TIMEOUT)
            time.sleep(settings.TRADESTAT_PAUSE)
            r.raise_for_status()
            status = _check(r.text, hs, year, month, measure)
            if status == "no_records":
                empties += 1
                if empties < 2:
                    continue
            save_raw(folder(hs) / f"{name}__{date.today():%Y%m%d}.html.gz", r.content,
                     "TradeStat MEIDB", URL, "&".join(f"{k}={v}" for k, v in data.items()), status)
            return status
        except (requests.RequestException, ValueError, AttributeError) as e:
            error = e
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{name}: {error}")


def load(hs: str, year: int, month: int, measure: str) -> dict | None:
    path = latest(folder(hs), stem(hs, year, month, measure))
    return parse_page(gzip.decompress(path.read_bytes()).decode("utf-8", "replace")) if path else None


def query_months() -> list[tuple[int, int]]:
    """Fewest queries that cover every month: each one returns a year and the year before."""
    ly, lm = settings.TRADESTAT_LATEST
    months = [(y, m) for y in range(settings.TRADESTAT_FIRST_YEAR, ly + 1, 2) for m in range(1, 13) if (y, m) <= (ly, lm)]
    if (ly - settings.TRADESTAT_FIRST_YEAR) % 2 == 0:
        months += [(ly - 1, m) for m in range(lm + 1, 13)]
    return months


def control_months() -> list[tuple[int, int]]:
    """Pages whose cumulative columns give full financial-year totals."""
    ly, lm = settings.TRADESTAT_LATEST
    return [(y, 3) for y in range(settings.TRADESTAT_FIRST_YEAR, ly + 1, 2)] + [(ly, lm)]


def _run(jobs: list, title: str) -> list[str]:
    failures, done, t0 = [], 0, time.time()
    with ThreadPoolExecutor(settings.TRADESTAT_WORKERS) as pool:
        futures = {pool.submit(fetch, *j): j for j in jobs}
        for f in as_completed(futures):
            done += 1
            try:
                f.result()
            except Exception as e:
                failures.append(str(e))
                print("FAILED", e, flush=True)
                if len(failures) >= 15:
                    pool.shutdown(cancel_futures=True)
                    print("Too many failures; stopping.", flush=True)
                    break
            if done % 50 == 0 or done == len(jobs):
                print(f"{title}: {done}/{len(jobs)} in {time.time() - t0:.0f}s, {len(failures)} failed", flush=True)
    return failures


def active_financial_years(hs: str) -> set[int]:
    """Financial years (by ending year) with any trade, read from the control pages."""
    years = set()
    for y, m in control_months():
        for measure in ("quantity", "usd_million"):
            page = load(hs, y, m, measure)
            if page:
                end = y + (m > 3)
                for fy, v in ((end - 1, page["total"][2]), (end, page["total"][3])):
                    if v:
                        years.add(fy)
    return years


def main() -> int:
    control = [(hs, y, m, k) for hs in HS_CODES for y, m in control_months() for k in MEASURES]
    if _run(control, "control pages"):
        return 1
    jobs = []
    for hs in HS_CODES:
        active = active_financial_years(hs)
        print(hs, "active financial years ending:", sorted(active), flush=True)
        # The first control page starts at FY2016-17, so Jan-Mar 2017 is covered too.
        jobs += [(hs, y, m, k) for y, m in query_months() for k in MEASURES
                 if {y + (m > 3), y - 1 + (m > 3)} & active]
    return 1 if _run(jobs, "monthly pages") else 0


if __name__ == "__main__":
    sys.exit(main())
