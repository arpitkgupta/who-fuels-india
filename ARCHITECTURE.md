# How Who Fuels India? works

For engineers. The [README](README.md) has the short version.

## Overview

```mermaid
flowchart LR
  W[Official websites] --> R[Original files with checksums]
  R --> C[Read and clean] --> P[(15 clean tables)]
  P --> V[Checks and source comparisons]
  P --> A[Calculations in Python]
  A --> E[Four small JSON files] --> S[React site]
  A --> T[490 saved what-if answers] --> J[Test: JavaScript gives the same]
```

Python does the work with the data. The site is plain files with no server, because the data changes only when it's collected
again. One what-if has to run in the browser, so it's written twice, and a test keeps the two equal.

| Part | Where |
|---|---|
| Collecting, reading, cleaning | `src/ingestion`, `src/cleaning`, `src/transformations`, `src/pipeline.py` |
| Checks and source comparisons | `src/validation` |
| Calculations, with the what-if in `scenario.py` | `src/analytics` |
| The files the site reads, described in [docs/data.md](docs/data.md) | `src/export_web.py`, `web/public/data` |
| The what-if in JavaScript, and its sentences | `web/src/scenario` |
| The picture | `web/src/flow` |
| The story, the proof and the sources | `web/src/story`, `web/src/proof` |

## What happens on a click

1. `WhatIf.jsx` keeps two facts: the fuel and the switched-off country. It writes them into the address, so a link opens the same view.
2. `cut()` works out the loss, what the others would have to add, and the bill. `inWords()` turns that into sentences.
3. `Flow` draws the result. It calculates nothing about the scenario itself.

## The data isn't in this repository

DGCI&S, which owns the trade data, allows only small portions to be passed on without permission ([terms](docs/source_register.md)).
So `data/processed` and `data/raw` stay out. The repository has the site's own files: yearly totals, shares and worked-out results.

Without the tables, the website and its tests work, and so do the Python tests that use made-up records. Tests that need the
real tables are skipped, and pytest says so. To rebuild the tables, read `src/ingestion` first: it loads public government servers,
slowly on purpose, and the source pages may have changed.

## Run it

The website needs Node 24:

```
cd web
npm ci
npm run dev
npm test
```

The Python part needs Python 3.13 (Windows shown):

```
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -rs
```

With the tables in place, `python -m src.export_web` and `python -m src.export_answers` write the site's files again.

## Decisions

| Chosen | Instead of | Why | What it costs |
|---|---|---|---|
| Plain files, no server | An app server and database | Nothing to keep running | The what-if has to run in the browser |
| The what-if written again in JavaScript | Every answer worked out in advance | A cut of any size works, and the files stay small | Two versions, kept equal by 490 saved answers |
| SVG drawn by hand | A chart library | The picture isn't a standard chart, and nothing extra is downloaded | More code of our own |
| Flag a doubtful record and keep it | Delete or correct it | It is what was published, and the reader can judge | Every calculation has to decide whether to use it |
| The missing seller's share is split by size | A model of contracts and shipping | Simple, and it can be tested on falls that really happened | It's a poor guide to who fills the gap: 64%, 52% and 38% right in three real cases |

## Limits

- The two official sources for crude oil differ by 13.2 million tonnes in 2025-26, and the cause isn't known.
- Coal has no fully independent source to compare with.
- The what-if leaves out contracts, refineries, stocks, sanctions and shipping.
- New data has to be collected and exported by hand.
