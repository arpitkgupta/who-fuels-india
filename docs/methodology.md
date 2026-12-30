# Methodology

## Which source is used for what

| Question | Source | Checked against |
|---|---|---|
| Imports by country, month, value | TradeStat | Its own year-to-date totals |
| National crude imports | PPAC if it covers both the period and the year before, otherwise TradeStat; never mixed in one calculation | Each other |
| National LNG imports | TradeStat | PPAC, which republishes the same DGCIS data |
| National coal imports | TradeStat | Coal Directory and Ministry of Coal |
| Crude and gas imports and production by year before April 2023 | MoSPI | PPAC in the two years both hold |
| Domestic supply | PPAC, Ministry of Coal | - |

Differences are graded match (within 0.5%), minor (within 5%) or material, and
kept in `reconciliation.csv`. Neither figure is altered.

LNG and coal checks compare data with one origin (DGCIS). They prove that this
project read and converted the data correctly, not that the data is right. The
PPAC crude comparison is the only one between separately compiled figures.

## Tariff codes

India's 8-digit codes change, so each commodity is a group of codes
(`config/commodity_config.py`).

- **Crude:** 27090000 until 2022-23, 27092000 during 2021-22, 27090010 from
  2022-23, and 27090090 (trace amounts).
- **Gas:** 27111100 is LNG. 27112100, gas in gaseous state, would hold pipeline
  imports; TradeStat records only trace amounts (31 kg since 2017, from the United Kingdom and
  the Netherlands), and a live check in December 2026 gave the same. LPG, propane and butane are
  excluded because they are petroleum products.
- **Coal:** coking is 27011910 plus 27011210. Non-coking is 27011100 (anthracite),
  27011200, 27011290, 27011920 (steam) and 27011990. Lignite (2702) and coke
  (2704) are excluded, as in the Ministry's coal total.

**Live check, December 2026.** TradeStat's own totals were requested again and compared with ours:
heading 2701 (six results, 2019 to 2026), heading 2709 (six), LNG (two) and 27112100 (the two months
with a record, and two without). All agree to rounding, so no code is missing in those months.

## Quantities

TradeStat labels every quantity "KGS". Dividing value by quantity shows otherwise:

| | Implied crude price, March 2021 | April 2021 onwards |
|---|---|---|
| Per reported unit | about US$ 450 | about US$ 0.5 to 0.8 |
| So the unit is | tonne | kilogram |

Coal changes at the same date. Gas is in kilograms throughout. The conversion is a
fixed dated rule; `validation/checks.py` tests every code and month against a
plausible price band, so a future change of unit would be reported as an error.

LNG in MMSCM is PPAC's own figure (1 million tonnes = 1,325 MMSCM). Tonnes of
crude, LNG and coal are never added together.

## Values and exchange rate

TradeStat publishes US$ million and Rs crore separately; both are kept as
published. The monthly exchange rate is Rs value / US$ value over all codes held.
It is the average rate at which these imports were converted, not an RBI
reference rate, and must be labelled as derived.

The crude and gas pages show RBI's published monthly average, and the derived rate only for months
RBI has not published. The two agree within 0.001% in all 114 shared months, which means
TradeStat converts at RBI's rate: it is not independent confirmation.

## Periods

Financial years run April to March. A financial year is compared with another only
when both have the same months. January to March 2017 is a part year.

TradeStat dates trade by customs record and PPAC by oil-company report, so single
months can differ widely while years are closer.

## Status of figures

TradeStat tags months F (final) or R (revised final); recent months may still be
revised. PPAC figures are provisional, and months it describes as prorated are
marked `prorated` and must be shown as estimates.

## Indicators (`src/analytics/indicators.py`)

| Indicator | Definition |
|---|---|
| Unit value | US$ value / tonnes. Also US$ per barrel for crude at 7.33 barrels a tonne (a world-average assumption, to be labelled). LNG is shown per MMBtu at 52 MMBtu a tonne (S&P Global convention; cargoes vary). Not shown where quantity is zero. Records marked `suspect` are left out |
| Month-on-month, year-on-year growth | (current / earlier - 1) x 100. Blank if either value is missing, the earlier one is zero, or the earlier months are not all held |
| Supplier share | Country / total x 100, by quantity or by value, never mixed |
| Share of India's supply (country page) | Share of a fuel's imports x its import dependency. Approximate: it combines TradeStat with PPAC or Ministry of Coal data |
| Unusual price month (country page) | Price over twice or under half the median supplier's that month, from 10,000 tonnes. Named, not removed |
| Supplier concentration (HHI) | Sum of squared percentage shares, 0 to 10,000. "Unspecified" origin counts in the total but not as a supplier |
| Supplier rank | 1 + the number of suppliers with a larger value. Equal values, compared to six decimals, share a rank and the next one is skipped (1, 2, 2, 4). "Unspecified" origin is not ranked |
| Crude import dependency | Imports / (imports + production) x 100. Production includes condensate. Crude exports and stock changes are ignored. Months come from PPAC. If a whole financial year or the year before it is not covered by months, yearly figures are used for both |
| Supplier diversification | By year: share of the three largest suppliers, number of suppliers, and number supplying at least 1%. "Unspecified" counts in the total but not as a supplier |
| Yearly change | Complete years only, TradeStat. The average price leaves out `suspect` records; quantity and value keep them |
| Gas import dependency | LNG imports / (LNG imports + net production) x 100, in MMSCM |
| Coal import dependency | Imports / (imports + raw coal production) x 100, by tonnage. Indian coal has a lower energy content, so this understates dependency by energy |

PPAC publishes its own dependency figure for petroleum based on product
consumption. The crude measure above is different and will not match it.

## Crude oil: joining MoSPI and PPAC

Yearly crude supply uses MoSPI to 2024-25 and PPAC after it. This is not mixing sources:
MoSPI prints the Petroleum Ministry's figures, and imports, production and refinery use equal
PPAC's (to rounding) in both shared years, 2023-24 and 2024-25. A test fails if that stops being
true. TradeStat is a different series and is never joined to either.

## Crude oil: TradeStat against PPAC in 2025-26

TradeStat is 13.2 million tonnes higher. What has been checked:

| Possible explanation | Finding |
|---|---|
| Reading or conversion error here | No. TradeStat's own total for heading 2709 in April 2025 is 29,637,732,935 kg, the same as ours |
| A missing or doubled tariff code | No. The heading total equals the sum of our codes |
| One faulty record | No. The April 2025 excess is spread over most large suppliers |
| Late recording of earlier cargoes | Partly possible. April prices are above those of nearby months for all ten largest suppliers. But the shortfall from December to March was 3.8 million tonnes, and by October 2026 the running total had fallen only from 15.3 to 9.8 |
| Crude really imported and stored | Not supported. It would leave 15.8 million tonnes unused in one year, against 4.5 the year before; PPAC's figure leaves 2.6 |

The cause is not established. No figure has been changed.

## Natural gas: joining MoSPI and PPAC, and units

Yearly gas supply uses MoSPI to 2024-25 and PPAC after it, as for crude: LNG imports and net
production agree to rounding in both shared years, and a test checks it. Net production is
gross production less gas flared and lost. Imports plus net production is what MoSPI calls
availability and PPAC calls consumption, so consumption is not an independent figure.

Supply stays in cubic metres and customs imports in tonnes. They are converted only to compare
them, at 1,325 cubic metres a tonne, the rate implied by PPAC's own LNG table in every month.
After conversion TradeStat is within 0.2% of MoSPI from 2021-22, but up to 4.5% below it before,
and PPAC's customs series is 10.9% below it in 2015-16 and 5.2% in 2016-17. The difference is in
the published import figures; its cause is not established. Neither figure is changed.

A financial year's dependency uses months if they cover it and the year before, otherwise
yearly figures for both, as for crude.

## Natural gas: exposure to world prices

- **Price gap:** India's average import price minus the World Bank price, US$ per MMBtu. India's
  price includes freight and insurance. Europe's is pipeline gas at the hub, not LNG.
- **How closely prices move together:** the correlation of percentage changes on the same month a
  year earlier, for the whole period and the latest 36 months. Levels are not used, because prices
  that merely drift upward look linked. Year-on-year changes overlap from month to month, so the
  figures rank the benchmarks and do not test them. They do not show cause.
- The split between spot and long-term contracts is not published in any source used here.

## Coal Consumption (MoSPI)

Coal Consumption (MoSPI) is the label used for this indicator everywhere. **It is not a measurement
of coal burned.** It represents coal despatched from Indian mines plus coal imports, and does not
necessarily represent actual coal burned or end-user consumption.

- **Evidence:** in all ten years, 2015-16 to 2024-25, the published figure equals the Coal Directory's
  despatch plus imports, to within its rounding to whole million tonnes. A test checks this.
- **What it leaves out:** changes in stocks held by power stations and other users, exports (1 to 3
  million tonnes a year), and coal used at the mines (0.1 to 0.3 million tonnes).
- **How it differs from availability:** MoSPI's availability is production + imports - exports - stock
  change. The two differ by up to 5 million tonnes a year. Neither is measured use.
- It is never calculated here for a year MoSPI has not published, and never used in dependency.

## Coal: supply by type and month

- Yearly production, despatch and coal types come from the Coal Controller's Coal Directory. 2025-26
  is the April-to-March figure in the Ministry's March 2026 report, and is provisional.
- Monthly production and despatch come from the Ministry's reports; the latest report wins. Where a
  report prints the despatch total only in the table by sector, that total is used.
- The months of 2025-26 add up to 2.5 (production) and 3.0 (despatch) million tonnes more than the
  printed April-to-March totals. Both are provisional and both are kept as printed; the effect on
  yearly dependency is under 0.1 points.
- **Dependency by type** compares coking imports with coking production, and the same for non-coking.
  Between 24% and 33% of coking production since 2019-20 is not of metallurgical grade, so dependency
  for steelmaking is higher than the chart shows. The step in 2017-18 follows the Directory's coking
  production, which falls from 61.7 to 40.1 million tonnes; the reason is not established.
- Despatch for 2019-20 is 707.176 in the Coal Directory and 0.406 lower in the older ten-year table.
  The Directory is used on the page; both are kept.
- The coal type is the one declared at customs. Anthracite is part of non-coking coal.

## Country names

`data/reference/countries.csv` maps TradeStat's spellings to one name and ISO
code. An unknown name is kept as printed and reported as an error. "Country" is
the one declared at customs: trading hubs such as Singapore, Switzerland and the
UAE may appear for goods produced elsewhere.

## Page calculations

**Combined import bill (Overview and Compare fuels):** TradeStat for every fuel and every year, so
the total can be compared between years. The Overview's crude card keeps PPAC, as on the crude page. A
note there gives both crude figures and the total with PPAC's: for 2025-26, US$ 174.8 billion by
TradeStat and 165.9 billion with PPAC. Until Phase 3D the total mixed the sources, and changed source between years.

**Currency:** TradeStat publishes each record in US dollars and rupees. Both are shown as published
and nothing is converted here. The rate they imply equals RBI's monthly average within 0.001% in all 114 shared months.
Bills are what customs recorded, with freight and insurance; they are not benchmark prices.

**Comparing fuels:** growth, HHI, top-three and top-five shares are calculated for each fuel
separately, by quantity. There is no combined HHI, and the three dependency percentages are never averaged.
Yearly growth uses complete years only; part years are marked with their number of months.

**Coal dependency, two methods:** the site uses imports / (imports + production). Compare fuels
also shows (imports - exports) / availability, where MoSPI's availability also allows for stock changes.
They differ by 0.9 points at most. The second stops at 2024-25. For crude and gas MoSPI's
availability is production plus net imports, so both methods give the same result.

**Energy content:** MoSPI's own energy balance, in tonnes of oil equivalent. Combined dependency is
imports / (imports + production) of the three fuels: 49.3% in 2015-16 and 46.0% in 2024-25
(provisional). It leaves out oil products, lignite and electricity, so it is not India's total energy dependency.

**Blank or zero:** "None" in a table, an empty cell in a CSV file and a gap in a share line mean TradeStat has no
record. 0.00 means a recorded import too small to show. Bills by month and year count "no record" as nothing
spent, because every month of TradeStat is held in full. Growth needs a record in both periods, so a supplier that
appears or disappears has none. A recorded zero does give -100%. A change in share counts "no record" as 0%.

**Rupees:** amounts are shown in Rs thousand crore everywhere (1 lakh crore = 100 thousand crore).

**Years compared (history page):** only years holding every chosen month are offered,
so a part year is compared only with the same months of other years.

**Volume and price split (history page):** volume effect = change in tonnes x average of
the two years' prices; price effect = change in price x average of the two years'
tonnages. They add up to the change in the bill. Records marked `suspect` are left out.

**Index (history page):** each fuel is divided by its own first chosen year, so tonnes of
different fuels are never compared.

## Scenario: a supplier sells less (`src/analytics/scenario.py`)

Arithmetic on the latest twelve months, not a forecast. Suspect records are left out.

- **Lost** = the supplier's tonnes x the chosen fall. **Days of imports** = lost / all tonnes x 365.
- **Replacement:** every other supplier adds in proportion to what it sells now. Imports without a named country are not scaled up.
- **Bill:** each month's lost tonnes are replaced at what the other suppliers charged in that month. The chosen price rise is then
  added to every price. A yearly average was tried first and dropped: it made Russian oil look dear because its cargoes fell in dear months.
- **Room to its best:** a supplier's largest twelve months in a row since January 2017, less what it sells now. It shows what was sold, not capacity.
- **Coking and other coal are kept apart** on the What if page. The Story page adds them together and says so.
- **Check against real falls:** the rule is given the twelve months before and the real fall. The score is the part of the lost
  tonnes it gives to the suppliers that really gained: LNG from Qatar 64%, crude from Iran 52%, crude from Iraq 38%. Demand changed in
  those years too, so gains need not equal the loss.
- **Not in it:** contracts, routes, sanctions, refinery needs, stocks, and any fall in demand.

## Suspicious records

**Coal, 2020-21:** TradeStat's total is 14.985 million tonnes above the Coal
Directory. It lists 17.5 million tonnes of South African steam coal for January
2021 at US$ 10.7 a tonne; neighbouring months are 2 to 3 million. The dollar
values of the two sources agree, so the error is in the quantity. Any page showing
2020-21 coal quantities, shares or unit values must say so.

Flagged in `data_quality_issues.csv` and left unchanged. Checks cover duplicates,
negative or missing values, periods, country names, page totals and unit values.

## Known limitations

- Records start in January 2017, so FY 2017-18, and any range starting before January 2018, has no complete earlier
  period. Changes there are N/A, and blank in tables and CSV files. Import dependency for FY 2017-18 keeps
  its change, because MoSPI's yearly figures go back to 2015-16.
- TradeStat and PPAC disagree on crude oil in 2025-26 and on recent crude prices. The
  cause is not established; both figures are shown.
- Import dependency ignores exports and stock changes, except in the second coal method on Compare
  fuels. For coal it is by weight, which understates dependency by energy.
- Import dependency by month starts in April 2023 for crude and gas and in August 2022 for coal.
- Coal Consumption (MoSPI) is despatch plus imports, not measured use. Gas consumption equals net production plus LNG
  imports in PPAC's data, so it is not a separate check.
- Supplier concentration uses the country declared at customs, not always the producer.
- Import prices include freight and insurance; world benchmarks do not.
- Most figures rest on one origin, customs data. Agreement with the Ministry of Coal and
  PPAC's LNG table shows correct reading, not independent confirmation.
