# Data dictionary

All tables are CSV files in `data/processed`, rebuilt by `python -m src.pipeline`.
Empty means not reported. Zero means the source reported zero.

## imports_monthly
One row per tariff code, country and month with any recorded trade.

| Column | Meaning |
|---|---|
| module | crude_oil, natural_gas or coal |
| category | crude_oil; lng, gaseous; coking, steam, anthracite, other_bituminous, other_coal |
| hs_code | 8-digit Indian tariff code. Read it as text |
| country, iso3 | Standard name and ISO code from `data/reference/countries.csv` |
| country_source | Name exactly as TradeStat prints it |
| country_mapped | False if the name is missing from the reference table |
| year, month, financial_year | Calendar period; financial year April to March |
| quantity_reported, reported_unit | Original figure and its true unit (t or kg) |
| quantity_tonnes | Standardised quantity |
| usd_million, inr_crore | Import value |
| suspect | True where quantity and value cannot both be right. Figures are unchanged |
| status | TradeStat's tag: R revised final, F final |

## exchange_rate_monthly
`inr_per_usd`: rupees per dollar implied by TradeStat's own values.

## exchange_rate_rbi_monthly
`inr_per_usd`: the Reserve Bank of India's monthly average, January 2017 to June 2026.
`edition` is the Handbook year it was read from; where editions overlap, the latest is used.

## national_supply_annual
By financial year, 2015-16 to 2024-25, from MoSPI's Energy
Statistics India 2026. `series`: crude_production (table 3.1), crude_net_imports (5.3),
crude_processed (6.1, printed in whole million tonnes); gas_gross_production and
gas_net_production (3.5), gas_net_imports (5.3). Crude and coal are in million tonnes, gas in
billion cubic metres (`unit`).

Coal: coal_imports, coal_exports, coal_stock_change (closing less opening stock) and
coal_availability (5.2), and **coal_consumption_mospi** (6.1, whole million tonnes).
Coal Consumption (MoSPI) is the label used for this indicator everywhere. **It is not a measurement
of coal burned.** It represents coal despatched from Indian mines plus coal imports, and does not
necessarily represent actual coal burned or end-user consumption. `provisional` marks years printed (P).

## benchmark_prices_monthly
`series`, `name`, `year`, `month`, `price`, `unit`, `source`.

## ppac_monthly
`series`: crude_import, crude_production, crude_processed, gas_gross_production,
gas_net_production, gas_consumption, lng_import, lng_import_dgcis. `measure`:
quantity, volume, usd_million, inr_crore. **Units differ between series; always
use the `unit` column.** `prorated` marks months PPAC says are estimates.

## coal_production_monthly
All-India raw coal, million tonnes. `ytd` is the printed April-to-date figure and
`reported_in` the report (YYYYMM) it came from. August 2022 to November 2026, no gaps.

## coal_despatch_monthly
The same columns for despatch: raw coal sent from Indian mines, without the mines' own use.

## coal_directory_annual
By financial year, 2015-16 to 2024-25, million tonnes, from the Coal Controller's Coal
Directory. `series`: production_ and despatch_ followed by coking, metallurgical (part of
coking), non_coking or total; and pithead_stock, the closing stock at the mines.

## coal_supply_annual
`coal_production` and `coal_despatch` by financial year, million tonnes.

## coal_import_official_annual
Published totals used as controls. `part_year` marks an incomplete year.

## energy_balance_annual
MoSPI's energy balance by financial year, 2015-16 to 2024-25, thousand tonnes of oil equivalent.
`module` (crude_oil, natural_gas, coal), `flow` (production, imports, exports, stock_change,
primary_supply), `value` with its sign as printed (exports are negative; a stock change is
negative when stocks rise), `provisional` (2024-25), `source_table`. 150 rows.

## Shared country list
`data/reference/countries.csv` gives each TradeStat spelling one name and ISO code. All three fuels
use it, so a country can be followed across fuels. `country_source` in `imports_monthly` keeps the original spelling.

## source_files
Copy of `data/raw/fetch_log.csv`: every downloaded file with its address, request, time,
size, SHA-256 and status (`no_records` means the source reported no trade).

## data_quality_issues
`check`, `severity` (error, warning, info), the record it refers to, and `detail`.

## reconciliation
`value_tradestat` against `value_reference`, with `difference_pct` and `result`:
match (within 0.5%), minor (within 5%) or material. Quantities in million tonnes.
