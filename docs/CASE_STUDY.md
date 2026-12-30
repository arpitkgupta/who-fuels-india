# How this was made

## The question

India buys most of its oil from other countries. Who are they, how fast can that change, and what would India lose if one stopped selling?

The numbers are public, but spread over ministry websites, Excel files and PDF reports. They use different units and years, and they
don't always agree.

## First a dashboard, then one idea

The first version was a dashboard with ten pages. It had the answers, but you had to know what to look for. This version starts with
one action: switch off a country. Everything else on the page explains or tests the result.

## Decisions that mattered

**Two sources are never treated as one.** TradeStat lists countries and goes back to 2017. PPAC, the oil ministry's data office, has national
totals. An early version used one for some years and the other for the rest, so two years couldn't be compared. Now TradeStat is never joined to another source. Yearly oil and gas supply does
join the statistics ministry's figures with PPAC's, because the two match in both years they share, and a test checks that.

**No record is not zero.** If a country has no record, showing 0 would claim it sold nothing.

**Sellers aren't always producers.** Customs records name the country declared. Singapore is India's fourth-largest seller of coking coal, but it is a trading hub.

**Tonnes of different fuels are never added.** A tonne of coal holds less energy than a tonne of oil. The bills are added, because they share a currency.

**Doubtful records are marked, not deleted.** Three records can't be right. They stay as published, and are left out of prices and the what-if.

## The mistake the tests missed

The dashboard was finished and every test passed. Another audit found one year wrong. The records start in January 2017, so for 2017-18 the
"year before" held only three months. The site compared twelve months with three and showed Russian crude up by 1,173%.

The tests had made the same comparison in the same way. They showed that the sum was right, not that the comparison made sense.
Now a part year is never compared with a full one.

## Testing the what-if on things that happened

A "what if" is easy to make and easy to believe. This one assumes that the other sellers fill a gap in proportion to their size. Three real falls can test that:

| Real fall | Lost fuel the rule gave to the right sellers |
|---|---|
| LNG from Qatar, year to October 2026 | 64% |
| Crude oil from Iran, 2019-20 | 52% |
| Crude oil from Iraq, year to October 2026 | 38% |

It shows how big a problem is. It's a poor guide to who would solve it.

The bill needed care too. Pricing the replacement at the year's average made Russian oil look dear, because more of it had arrived in
the dearer months. Each month is now priced separately.

## The same sum in two languages

The what-if was tested in Python, but the site has no server, so it had to be written again in JavaScript. Python saved 490 answers: every seller
of four fuels, in five settings. A test compares each one. Deliberate mistakes were put in to check that the test catches them, and it did.

## What stays unknown

- Why the two official counts of crude oil are 13.2 million tonnes apart in 2025-26.
- Whether coal's figures are right at the origin. The Coal Directory caught one bad record, but it starts from the same customs data.
