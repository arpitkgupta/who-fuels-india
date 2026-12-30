"""Indian tariff (ITC-HS) codes used by each module.

`category` is the analytical class. Coal categories follow the Ministry of Coal
convention, checked against Coal Directory totals: coking = 27011910 + 27011210,
non-coking = every other 2701 code below, anthracite included.
Codes were taken from TradeStat's own 8-digit listings (FY2018-19, FY2022-23,
FY2025-26). A code missing from here is a data gap, so totals are reconciled
against PPAC and Ministry of Coal figures.
"""
from typing import NamedTuple


class HSCode(NamedTuple):
    module: str
    category: str
    label: str


HS_CODES = {
    "27090000": HSCode("crude_oil", "crude_oil", "Petroleum crude (code used to FY2022-23)"),
    "27090010": HSCode("crude_oil", "crude_oil", "Petroleum crude (current code)"),
    "27090090": HSCode("crude_oil", "crude_oil", "Other crude oils from bituminous minerals"),
    "27092000": HSCode("crude_oil", "crude_oil", "Petroleum crude (transitional code, FY2021-22)"),
    "27111100": HSCode("natural_gas", "lng", "Liquefied natural gas"),
    "27112100": HSCode("natural_gas", "gaseous", "Natural gas in gaseous state"),
    "27011100": HSCode("coal", "anthracite", "Anthracite"),
    "27011200": HSCode("coal", "other_bituminous", "Bituminous coal (code since split)"),
    "27011210": HSCode("coal", "coking", "Bituminous coal: coking coal"),
    "27011290": HSCode("coal", "other_bituminous", "Bituminous coal: other"),
    "27011910": HSCode("coal", "coking", "Other coal: coking coal"),
    "27011920": HSCode("coal", "steam", "Other coal: steam coal"),
    "27011990": HSCode("coal", "other_coal", "Other coal: other"),
}

# TradeStat "Values in" options.
MEASURES = {"usd_million": "1", "quantity": "2", "inr_crore": "3"}

# TradeStat labels every quantity "KGS", but implied prices show that coal and
# crude were reported in tonnes up to March 2021 (about US$ 400 per unit for
# crude) and in kilograms from April 2021 (about US$ 0.5). Gas codes are in
# kilograms throughout. validation.checks tests this rule against every month.
TONNES_UNTIL = (2021, 3)
TONNES_CHAPTERS = ("2701", "2709")

# Official totals that TradeStat is known to contradict because of an error in
# TradeStat itself: (category, financial year) -> excess in million tonnes.
# January 2021 lists 17.5 Mt of South African steam coal at US$ 10.7 a tonne, when
# neighbouring months are 2 to 3 Mt. The Coal Directory total excludes the excess.
# The record is kept as published and marked `suspect`.
KNOWN_SOURCE_ERRORS = {("non_coking", "2020-21"): 14.985, ("total_coal", "2020-21"): 14.985}

# Plausible import price in US$ per tonne, used to catch unit errors. The bands
# are wide on purpose: a wrong unit is a factor of 1,000. Crude goes down to 50
# because heavy Venezuelan oil really cost about US$ 75 a tonne in April 2020.
PLAUSIBLE_USD_PER_TONNE = {"crude_oil": (50, 1500), "natural_gas": (80, 3000), "coal": (20, 1000)}

# Suppliers named in composition charts: the six largest by quantity over the whole
# record. The position fixes the colour, so it must not change with filters, and a
# country named for several fuels keeps its position in each list.
NAMED_SUPPLIERS = {
    "crude_oil": ["Iraq", "Russia", "Saudi Arabia", "United Arab Emirates", "United States", "Nigeria"],
    "coal": ["Indonesia", "Russia", "Australia", "South Africa", "United States", "Singapore"],
    "natural_gas": ["Qatar", "Angola", "Oman", "United Arab Emirates", "United States", "Nigeria"],
}

# Cubic metres of gas (standard conditions) from a tonne of LNG: the rate PPAC uses in its own LNG table.
SCM_PER_TONNE_LNG = 1325
