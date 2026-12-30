"""Indian financial-year helpers. FY '2024-25' runs April 2024 to March 2025."""
import calendar

import pandas as pd


def fy_label(year: int, month: int) -> str:
    start = year if month >= 4 else year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def fy_from_end(end_year: int) -> str:
    return fy_label(end_year, 3)


def fy_month_to_calendar(fy_start: int, month: int) -> tuple[int, int]:
    """Calendar (year, month) of a month inside the financial year starting in fy_start."""
    return (fy_start if month >= 4 else fy_start + 1), month


def period_label(year, month, financial_year=None) -> str:
    """Readable period for a record that may lack some of its parts.

    Month and year: "2025-04". Month and financial year only: a year-to-date total,
    "Apr 2025 to Oct 2025". Financial year only: "2025-26".
    """
    has_fy = isinstance(financial_year, str) and financial_year[:4].isdigit()
    if pd.notna(year) and pd.notna(month):
        return f"{int(year)}-{int(month):02d}"
    if pd.notna(month) and has_fy:
        start = int(financial_year[:4])
        end, m = fy_month_to_calendar(start, int(month))
        return f"Apr {start}" if m == 4 else f"Apr {start} to {calendar.month_abbr[m]} {end}"
    return financial_year if has_fy else str(int(year)) if pd.notna(year) else "Not stated"
