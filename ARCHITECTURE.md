# How Who Fuels India? works

For engineers. The [README](README.md) has the short version.

**Status:** the Python part is finished and tested. The website and the export step are *planned*.

## Overview

```mermaid
flowchart LR
  W[Official websites] --> R[Original files with checksums]
  R --> C[Read and clean] --> P[(15 clean tables)]
  P --> V[Checks and source comparisons]
  P --> A[Calculations]
  A --> E["Export to JSON (planned)"] --> S["React site (planned)"]
```

Python does all the work with the data. The planned site is plain files with no server, because the data changes only when it's
collected again.

## Run it (Windows, Python 3.13)

```
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest
```

The clean tables are included. The original downloads (166 MB) aren't: `data/processed/source_files.csv` lists each one's
address, date and checksum.

## Data

`data/processed/imports_monthly.csv` is the main table: one row for each month, tariff code and country, with quantity, value
in dollars and value in rupees. The [data dictionary](docs/data_dictionary.md) has every column.

## Decisions

| Chosen | Instead of | Why | What it costs |
|---|---|---|---|
| Plain files, no server | An app server and database | Nothing to keep running, and free hosting that doesn't sleep | The what-if has to run in the browser |
| The what-if written again in JavaScript (*planned*) | Every answer worked out in advance | Visitors can choose any cut and price | Two versions, kept equal by comparing them in tests |
| Flag a doubtful record and keep it | Delete or correct it | It is what was published, and the reader can judge | Every calculation has to decide whether to use it |
| Blank when there's no record | Zero | "No record" and "sold nothing" are different claims | More cases to handle on the page |
| The missing supplier's share is split by size | A model of contracts and shipping | Simple, and it can be tested on falls that really happened | It's a poor guide to who fills the gap: it placed 64%, 52% and 38% of the lost fuel correctly in three real cases |

## Limits

- The two official sources for crude oil differ by 13.2 million tonnes in 2025-26, and the cause isn't known.
- Coal has no fully independent source to compare with.
- The what-if is arithmetic on past records. It leaves out contracts, refineries, stocks, sanctions and shipping.
