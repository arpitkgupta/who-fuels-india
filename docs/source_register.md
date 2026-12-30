# Source register

Collected on 30 December 2026. Exact URL, time and checksum for every file:
`data/processed/source_files.csv`.

## In use

| Source | Data | Frequency and coverage | Original units | Status of figures |
|---|---|---|---|---|
| [TradeStat MEIDB](https://tradestat.commerce.gov.in/meidb/commodity_wise_all_countries_import) (Department of Commerce, DGCI&S) | Imports by tariff code and country | Monthly, Jan 2017 to Oct 2026 | Quantity (see methodology), US$ million, Rs crore | R = revised final, F = final |
| [PPAC import/export](https://ppac.gov.in/import-export) | National crude imports | Monthly, Apr 2023 to Nov 2026 | '000 tonnes, US$ million, Rs crore | Provisional; Oct-Nov 2026 prorated |
| [PPAC LNG imports](https://ppac.gov.in/natural-gas/import) | National LNG imports | Monthly, Apr 2011 to Nov 2026 | Million tonnes, MMSCM, US$ million, Rs crore | Nov 2026 prorated |
| PPAC [crude production](https://ppac.gov.in/production/indigenous-crude-oil), [processing](https://ppac.gov.in/production/crude-processing) | Domestic crude | Monthly, Apr 2023 to Nov 2026 | Million tonnes; '000 tonnes | Provisional |
| PPAC [gas production](https://ppac.gov.in/natural-gas/production), [consumption](https://ppac.gov.in/natural-gas/consumption) | Domestic gas | Monthly, Apr 2023 to Nov 2026 | MMSCM | Provisional |
| [Coal Directory 2024-25, chapter 8](https://coal.gov.in/sites/default/files/2024-03/chap8180326.pdf) | Coal import totals | Annual 2015-16 to 2024-25; monthly 2024-25 | Million tonnes, Rs million, US$ million | Final |
| [Coal Controller, Coal Directory of India 2024-25](https://www.coalcontroller.gov.in/files/annual_coal_directories_document/28-11-2025a-stc.pdf) | Production and despatch by coal type, pithead stock | Annual, 2015-16 to 2024-25 | Million tonnes | Final |
| [Ministry of Coal, ten-year table](http://coal.gov.in/sites/default/files/2021-01/productiondata_tenyear.pdf) | Raw coal production, despatch | Annual, 2015-16 to 2024-25 | Million tonnes | Final |
| [Ministry of Coal, monthly statistics](https://coal.gov.in/public-information/monthly-statistics-at-glance) | Raw coal production and despatch | Monthly, Aug 2022 to Nov 2026 | Million tonnes | Provisional |
| [Ministry of Coal, production and supplies](https://coal.gov.in/major-statistics/production-and-supplies) | Coal import totals | Annual, 2021-22 to 2025-26, and Apr-Sep 2026 | Million tonnes | Current year provisional |
| [World Bank Pink Sheet](https://www.worldbank.org/en/research/commodity-markets) | Brent, WTI, Dubai, LNG Japan, Henry Hub, European gas, Australian and South African coal | Monthly, from 1960 at the earliest, to Nov 2026 | US$ per bbl, mmbtu or tonne | Published averages |
| [MoSPI, Energy Statistics India 2026](https://www.mospi.gov.in/uploads/publications_reports/publications_reports1776236408576_e41fac2e-cde2-4002-9055-aa42a4140c25_Energy_Statistics_India_2026_Final.pdf) | Crude production, net imports, refinery use; gas production and net imports; coal imports, exports, stock change, availability and Coal Consumption (MoSPI), which is despatch plus imports and not coal burned | Annual, 2015-16 to 2024-25 | Million tonnes; billion cubic metres | 2024-25 provisional |
| RBI Handbook of Statistics, [2021](https://rbi.org.in/Scripts/PublicationsView.aspx?id=20602), [2025](https://rbi.org.in/Scripts/PublicationsView.aspx?id=23378) and [2026](https://rbi.org.in/Scripts/PublicationsView.aspx?id=24030) editions | Rupees per US$, monthly average | Monthly, Jan 2017 to Jun 2026 | Rs per US$ | Published averages |

The World Bank is not named in `masters.md`. It was added because EIA refused
automated requests and one file covers every benchmark the three modules need.

MoSPI's 2026 report also supplies the energy balance used on the Compare fuels page (Annexure IV, Tables I
to VIII, for 2015-16 to 2022-23; Tables 7.2 and 7.6 for the two latest years). It needed no new download.

## Checked but not used

| Source | Finding on 30 December 2026 |
|---|---|
| EIA | File downloads returned 403; the API needs a free key |
| IEA, OPEC | Returned 403 to automated requests |
| MoPNG | The statistics addresses tried returned "not found"; its yearly figures are taken from MoSPI, which reprints them |
| data.gov.in | Home page loads; datasets not examined |

## Used only to cross-check

Not in the dashboard. Read online on 30 December 2026.

| Source | Used for | Independence |
|---|---|---|
| [GIIGNL Annual Report 2026](https://www.worldlngsummit.com/media/5stjrkng/2026-giignl-annual-report.pdf) | LNG imports in 2024 and 2025, by supplier in 2025 | Separate from customs: its members and Kpler ship tracking |
| [Reuters, on Yahoo Finance](https://finance.yahoo.com/news/opec-regains-share-india-russian-155130777.html) | Russia's share of crude in 2025 | "Trade data"; origin not stated |
| [MCX report, in The Tribune](https://www.tribuneindia.com/news/business/indias-coal-imports-turn-steel-centric-as-metallurgical-coal-demand-rises/) | Coal imports in FY 2025-26 | Origin not stated |

## Not yet sourced

- Monthly crude and gas supply before April 2023: PPAC's pages offer four years. Yearly crude and gas are taken from MoSPI.
- Measured coal consumption. MoSPI's annual series is used, labelled Coal Consumption (MoSPI): it equals
  despatch plus imports, so it shows coal supplied to users and not coal burned.
- Monthly production by coal type for all India: some 2025-26 reports print it for Coal India only.
- Pipeline gas imports: see methodology.

## Terms on reuse

Read on 30 December 2026. This is what each publisher says, not legal advice.

| Publisher | What it says | Where |
|---|---|---|
| DGCI&S, whose trade data TradeStat shows | Copyright is reserved. Only "small portions", not for commercial use and with acknowledgement, may be reproduced or passed on without permission from its Director General | [Metadata, 3.1](https://trade-analytics.commerce.gov.in/public/de/quickfiles/Metadata_Final_TIA.pdf) of the Commerce Department's trade portal |
| The same portal | Outputs and visualisations may be cited with attribution; the underlying data must not be reproduced or redistributed | [Data disclaimer](https://trade-analytics.commerce.gov.in/public/de/quickfiles/Data_Disclaimer_Public_Page.pdf) |
| Department of Commerce | Contents of its website may not be reproduced without permission | [Copyright policy](https://www.commerce.gov.in/files/2025-05/Copyright.pdf) |
| PPAC | Free of charge "after taking proper permission by sending a mail"; accurate, with the source shown prominently | [Website policies](https://ppac.gov.in/website-policies) |
| Reserve Bank of India | May be reproduced accurately, with acknowledgement | [Disclaimer](https://www.rbi.org.in/Scripts/Disclaimer.aspx) |
| World Bank | Its general site terms allow non-commercial use with attribution | [Terms](https://www.worldbank.org/ext/en/legal/terms-conditions) |

Not found yet: a policy on TradeStat's own pages, and those of the Ministry of Coal, the Coal Controller and MoSPI.
