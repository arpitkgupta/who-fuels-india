import { readFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { spread } from './chart.js';
import { billFigures, crudeFigures, daysIn, dependencyFigures, lngFigures } from './figures.js';

const read = (name) => JSON.parse(readFileSync(`public/data/${name}.json`));
const story = read('story');
const { fuels } = read('what_if');
const table = read('table');

/** Largest named seller of crude oil in a year, from the full table: story.json puts most countries under "Other". */
const largestCrudeSeller = (year) =>
  table.rows.filter(([fuel, country, y]) => fuel === 'crude_oil' && y === year && country !== 'Unspecified')
    .reduce((best, row) => (row[3] > best[3] ? row : best))[1];

// The next four tests guard words that are written by hand. If new data breaks one, rewrite the sentence.
test('"Nine in ten barrels", "coal went the other way", "India digs most of its own"', () => {
  const { first, now } = dependencyFigures(story.dependency);
  expect(now.crudeOil).toBeGreaterThanOrEqual(85);
  expect(now.crudeOil).toBeLessThan(95);
  expect(now.crudeOil).toBeGreaterThan(first.crudeOil);
  expect(now.coal).toBeLessThan(first.coal);
  expect(now.coal).toBeLessThan(50);
});

test('"Russia went from almost nothing to first place", "Iraq, the largest seller before"', () => {
  const { before, now } = crudeFigures(story.crudeShares);
  const russia = story.crudeShares.countries.find((c) => c.country === 'Russia').shares;
  expect(Math.max(...russia.slice(0, before.index + 1))).toBeLessThan(3);
  expect(largestCrudeSeller(before.year)).toBe('Iraq');
  expect(largestCrudeSeller(now.year)).toBe('Russia');
});

test('"In one year, Qatar’s share fell"', () => {
  const { before, now, lowestUntilThen } = lngFigures(story.lngShares);
  const [y, m] = now.month.split('-');
  expect(before.month).toBe(`${y - 1}-${m}`);
  expect(now.Qatar).toBeLessThan(before.Qatar);
  expect(now.Qatar).toBeLessThan(lowestUntilThen);
});

test('"can still be revised" is said of the part year and the newest LNG months, and complete years are final', () => {
  const lastFull = billFigures(story.bill).latest.year;
  const newest = story.bill.years.at(-1);
  for (const { revisableFrom } of fuels) expect(revisableFrom).toBe(`${newest.year.slice(0, 4)}-04`);
  expect(newest.months).toBeLessThan(12);
  expect(story.crudeShares.years.at(-1)).toBe(lastFull);
  expect(lngFigures(story.lngShares).now.month >= fuels.find((f) => f.id === 'lng').revisableFrom).toBe(true);
});

test('a part year is never the latest or the dearest', () => {
  const year = (name, months, crudeOil) => ({ year: name, months, crudeOil, lng: 0, coal: 0 });
  const { latest, dearest } = billFigures({ years: [year('2023-24', 12, 366), year('2024-25', 12, 73), year('2025-26', 7, 900)] });
  expect([latest.year, dearest.year]).toEqual(['2024-25', '2023-24']);
  expect(billFigures({ years: [year('2023-24', 12, 366)] }).millionADay).toBe(1000); // a leap year has 366 days
  expect(daysIn('2024-25')).toBe(365);
});

test('labels that would touch are moved apart and keep their order', () => {
  expect(spread([110, 100, 300], 24)).toEqual([124, 100, 300]);
});
