// Turns story.json into the figures the four parts talk about. No words for the page are made here.

export const percent = (share) => `${Math.round(share)}%`;
export const billion = (usd) => `US$\u00a0${Math.round(usd)}\u00a0billion`;
export const change = (before, now) => (now > before ? 'up from' : 'down from');
export const monthName = (month) =>
  new Date(`${month}-01T00:00:00Z`).toLocaleDateString('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });

const largest = (items, value) => items.reduce((best, item) => (value(item) > value(best) ? item : best));
const sharesOf = (block, country) => block.countries.find((c) => c.country === country).shares;

/** Days in an Indian financial year, April to March: "2023-24" has a 29 February. */
export function daysIn(year) {
  const start = Number(year.slice(0, 4));
  return (Date.UTC(start + 1, 3, 1) - Date.UTC(start, 3, 1)) / 86_400_000;
}

export function dependencyFigures({ years }) {
  return { first: years[0], now: years.at(-1), provisional: years.filter((y) => y.provisional).map((y) => y.year) };
}

export function billFigures(bill) {
  const years = bill.years.map((y) => ({ ...y, total: y.crudeOil + y.lng + y.coal, full: y.months === 12 }));
  const full = years.filter((y) => y.full);
  const latest = full.at(-1);
  return {
    years,
    latest,
    dearest: largest(full, (y) => y.total),
    millionADay: (latest.total * 1000) / daysIn(latest.year),
    crudePart: (latest.crudeOil / latest.total) * 100,
  };
}

/** Russia's story starts in the year before its largest one-year rise. */
export function crudeFigures(crudeShares) {
  const russia = sharesOf(crudeShares, 'Russia');
  const last = russia.length - 1;
  const places = russia.map((_, i) => i);
  const jump = largest(places.slice(1), (i) => russia[i] - russia[i - 1]);
  const at = (i) => ({
    index: i,
    year: crudeShares.years[i],
    ...Object.fromEntries(crudeShares.countries.map((c) => [c.country, c.shares[i]])),
  });
  return { before: at(jump - 1), after: at(jump), peak: at(largest(places, (i) => russia[i])), now: at(last) };
}

/** Each point covers twelve months, so the fair comparison is twelve places back. */
export function lngFigures(lngShares) {
  const last = lngShares.months.length - 1;
  const yearBefore = last - 12;
  const at = (i) => ({
    index: i,
    month: lngShares.months[i],
    ...Object.fromEntries(lngShares.countries.map((c) => [c.country, c.shares[i]])),
  });
  return {
    now: at(last),
    before: at(yearBefore),
    lowestUntilThen: Math.min(...sharesOf(lngShares, 'Qatar').slice(0, yearBefore + 1)),
    // One point a year: these windows don't overlap, and a table of every month would be tiring to listen to.
    yearly: lngShares.months.map((_, i) => i).filter((i) => (last - i) % 12 === 0).map(at),
  };
}
