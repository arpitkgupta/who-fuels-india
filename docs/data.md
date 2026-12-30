# The files the site reads

`python -m src.export_web` writes five JSON files to `web/public/data/` from the clean tables in
`data/processed`. The site reads these and nothing else. Every figure on a page comes from one of them,
or is worked out from one by the what-if arithmetic below.

| File | Used by | Size |
|---|---|---|
| `meta.json` | any page that says how much data is behind it | under 1 KB |
| `what_if.json` | the picture and the what-if | 24 KB |
| `story.json` | the story | 5 KB |
| `proof.json` | "Does this rule work?" and "How we checked" | 10 KB |
| `table.json` | the table and its download. Load it only when that part is opened | 59 KB |

## Rules for every file

- **`null` means no record. `0` means a recorded amount too small to register.** Show `null` as "no record", never as zero.
- Months are `"2026-10"`. Years are Indian financial years, April to March: `"2025-26"`.
- Tonnes have 3 decimals, US$ million 2, percentages 2. Round for reading in the page, not in the file.
- Never add tonnes of different fuels.
- Show each block's `source` and its period near its figures.
- The examples below are shortened. `...` stands for more of the same.

Fuel ids, in this order: `crude_oil`, `lng`, `coking_coal`, `other_coal`. The two coals are kept apart because one cannot
replace the other. Countries are named as in `data/reference/countries.csv`; `iso3` is the ISO code from the same file.

## meta.json

```json
{"months": {"from": "2017-01", "to": "2026-10", "count": 118}, "importRecords": 7697, "sourceFiles": 1716}
```

`importRecords`: customs records of crude oil, LNG and coal; one record is one tariff code, country and month.
`sourceFiles`: official files downloaded, of every kind. Made by `meta`.

## what_if.json

```json
{"source": "TradeStat",
 "window": ["2025-11", "2025-12", "...", "2026-10"],
 "fuels": [
   {"id": "crude_oil", "label": "Crude oil", "revisableFrom": "2026-04",
    "suppliers": [
      {"country": "Russia", "iso3": "RUS",
       "tonnes": [7712601.208, 5782981.271, "..."],
       "usdMillion": [3722.14, 2714.02, "..."],
       "bestYearTonnes": 90572280.127}],
    "unspecified": null}]}
```

| Field | Meaning |
|---|---|
| `window` | the twelve months the scenario starts from, oldest first |
| `label` | the fuel's name on the page |
| `revisableFrom` | from this month on, TradeStat may still revise its figures. `null` if none |
| `suppliers` | every named country with more than 0 tonnes in the window, largest first |
| `tonnes`, `usdMillion` | twelve values in the order of `window`. `null` is a month without a record |
| `bestYearTonnes` | its largest twelve months in a row since January 2017. What it has sold, not what it could sell |
| `unspecified` | imports whose country isn't named, with `tonnes` and `usdMillion`; `null` if there are none. It counts in the total, but it is not a country: it can't be switched off and never fills a gap |

Records whose weight and value cannot both be right (`suspect`) are left out, as in `scenario.py`.
Made by `what_if`, with `scenario.best_year`.

### The what-if arithmetic

The browser does what `cut` in `src/analytics/scenario.py` does. A supplier sells `fall` % less, `replaced` % of that is
bought from the others, and every price goes up by `priceRise` %. Count `null` as 0 when adding.

1. `total` = all tonnes in the window, `unspecified` included. `own` = the chosen supplier's tonnes.
2. `lost` = own x fall / 100. `replacedTonnes` = lost x replaced / 100.
3. `days` = lost / total x 365. **Days of imports, not days until India runs out.**
4. `rest` = tonnes of the other named suppliers. Each one's `extra` = its tonnes / rest x replacedTonnes.
5. `rise` = replacedTonnes / rest x 100: how much more every other supplier must sell, %.
6. `room` = bestYearTonnes less its tonnes now, at least 0. `covered` = sum of the smaller of extra and room / sum of extra x 100.
   It is `null` when nothing is replaced.
7. `bill` = all US$ million in the window. For each month, the others' price = their US$ / their tonnes, `unspecified`
   included; in a month when they sold nothing, use their price over the whole window.
   `newBill` = (bill - own US$ x fall / 100 + sum over months of own tonnes x that price x fall / 100 x replaced / 100) x (1 + priceRise / 100).

A test compares this with Python's answers for every supplier.

## story.json

```json
{"dependency": {"source": "MoSPI, PPAC and Ministry of Coal", "unit": "% of supply that is imported",
   "years": [{"year": "2025-26", "provisional": true, "crudeOil": 89.82, "naturalGas": 50.07, "coal": 19.14}]},
 "bill": {"source": "TradeStat", "unit": "US$ billion",
   "years": [{"year": "2026-27", "months": 7, "crudeOil": 107.781, "lng": 12.774, "coal": 18.623}]},
 "crudeShares": {"source": "TradeStat", "unit": "% of crude oil imports, by weight",
   "years": ["2017-18", "..."], "countries": [{"country": "Russia", "shares": [1.36, "..."]}]},
 "lngShares": {"source": "TradeStat", "unit": "% of LNG imports, by weight, over the twelve months up to each month",
   "months": ["2017-12", "..."], "countries": [{"country": "Qatar", "shares": ["..."]}]}}
```

- `dependency`: imports / (imports + India's own production). `naturalGas` is all gas, not only LNG. For coal it is by weight,
  and Indian coal holds less energy, so coal's figure is on the low side. `provisional` applies to the year as a whole.
  From `cross.yearly_dependency`.
- `bill`: US dollars can be added across fuels, tonnes can't. **A year with `months` under 12 is a part year:** say so, and never
  compare it with a full one. From `cross.monthly_bills`.
- `crudeShares`: complete years only. Russia, Iraq, Saudi Arabia and `Other`, which is everyone else together. From `com.supplier_mix`.
- `lngShares`: Qatar, United States and Oman; the rest is not listed, so they don't add up to 100. Each point covers twelve
  months, so compare a point with the one twelve places before it. Made by `story_lng`.

The titles of the story parts are fixed words. `test_headlines_are_still_true` fails if new data makes one untrue.

## proof.json

```json
{"source": "TradeStat",
 "realFalls": [
   {"fuel": "lng", "country": "Qatar", "before": {"from": "2024-11", "to": "2025-10"}, "after": {"from": "2025-11", "to": "2026-10"},
    "soldBeforeTonnes": 12247261.883, "soldAfterTonnes": 5011837.209, "rightPercent": 64.29,
    "suppliers": [{"country": "Oman", "expectedTonnes": 989260.199, "actualTonnes": 2586262.497}]}],
 "checks": {
   "partYear": {"country": "Russia", "fuel": "crude_oil", "year": "2017-18", "monthsHeldInYearBefore": 3,
     "tonnes": 2963759.0, "tonnesYearBefore": 232894.0, "wrongChangePercent": 1172.6},
   "southAfricanCoal": {"country": "South Africa", "month": "2021-01", "months": ["2020-10", "..."], "tonnes": [2768390.0, "..."],
     "usdPerTonne": [56.66, "..."], "aboveCoalDirectoryMillionTonnes": 14.985},
   "oilSources": {"unit": "million tonnes of crude oil",
     "years": [{"year": "2025-26", "tradeStat": 259.793, "ppac": 246.601, "gap": 13.192}]}}}
```

- `realFalls`: Qatar's LNG, Iran's crude, Iraq's crude. `rightPercent` is the part of the lost tonnes that the rule gave to the
  suppliers that really gained. `suppliers` is sorted by what each really added; a negative `actualTonnes` sold less. Demand
  changed too, so gains need not add up to the loss. From `scenario.replay`.
- `partYear`: a mistake the old version of this site made and a check caught. It set twelve months against the three held of
  the year before. `wrongChangePercent` is that wrong answer: never show it as a real change.
- `southAfricanCoal`: steam coal in the odd month and three months either side. The record is kept as published.
- `oilSources`: two official counts of the same oil; `gap` is TradeStat less PPAC. The cause isn't known. From `com.source_gap`.

## table.json

```json
{"source": "TradeStat", "columns": ["fuel", "country", "year", "tonnes", "usdMillion", "suspect"],
 "years": [{"year": "2026-27", "months": 7}],
 "rows": [["crude_oil", "Algeria", "2017-18", 1963346.0, 867.19, false]]}
```

Every fuel, country and year with a record, as published: suspect records are included, and `suspect` is `true` where a row
holds one. So a total here can differ from `what_if.json`. A missing row means no record. `Unspecified` can appear as a
country. Mark years with fewer than 12 `months`. Made by `table`.

## Changing this

Change this page first, then `src/export_web.py`, then the site.
