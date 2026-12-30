"""Rebuild every processed table from the raw files. Makes no network requests.

Run: python -m src.pipeline
"""
import sys

import pandas as pd

from config import settings
from src.cleaning import official_parser as official
from src.transformations.imports import build_imports, exchange_rate, kg_divisor, read_pages
from src.validation.checks import page_checks, run_checks, suspect_records
from src.validation.reconciliation import reconcile


def main() -> int:
    rows, totals = read_pages()
    imports = build_imports(rows)
    imports["suspect"] = suspect_records(imports)
    ppac = official.ppac_monthly()
    directory_annual, directory_monthly = official.coal_directory()
    coal_monthly, despatch_monthly, skipped = official.coal_monthly_reports()
    issues = pd.concat([run_checks(imports, settings.TRADESTAT_LATEST), page_checks(rows, totals)], ignore_index=True)
    if skipped:
        extra = pd.DataFrame({"check": "unparsed_file", "severity": "warning", "module": "coal", "detail": skipped})
        issues = pd.concat([issues, extra], ignore_index=True)
    ministry = official.ministry_import_table()
    national = official.national_supply_annual()
    tables = {
        "imports_monthly": imports,
        "exchange_rate_monthly": exchange_rate(imports),
        "exchange_rate_rbi_monthly": official.rbi_exchange_rate(),
        "benchmark_prices_monthly": official.world_bank_prices(),
        "ppac_monthly": ppac,
        "national_supply_annual": national,
        "energy_balance_annual": official.energy_balance_annual(),
        "coal_production_monthly": coal_monthly,
        "coal_despatch_monthly": despatch_monthly,
        "coal_directory_annual": official.coal_directory_annual(),
        "coal_supply_annual": official.coal_supply_annual(),
        "coal_import_official_annual": pd.concat([directory_annual.assign(source="Coal Directory 2024-25", part_year=False),
                                                  ministry.assign(source="Ministry of Coal web table")], ignore_index=True),
        "source_files": pd.read_csv(settings.FETCH_LOG),
        "data_quality_issues": issues,
        "reconciliation": reconcile(imports, totals, ppac, directory_annual, directory_monthly, ministry, kg_divisor, national),
    }
    settings.PROCESSED.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        df.to_csv(settings.PROCESSED / f"{name}.csv", index=False, encoding="utf-8")
        print(f"{name}: {len(df):,} rows")
    print("\nIssues:", issues.groupby(["severity", "check"]).size().to_string(), sep="\n")
    r = tables["reconciliation"]
    print("\nReconciliation:", r.groupby(["comparison", "reference", "measure"]).result.value_counts().unstack(fill_value=0).to_string(), sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
