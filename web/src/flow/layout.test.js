import { readFileSync } from 'node:fs';
import { describe, expect, test } from 'vitest';
import { arrange, daysOf, daysText, extraText, extraTonnes, linesFor, wrap } from './layout.js';

const { fuels } = JSON.parse(readFileSync('public/data/what_if.json'));
const answers = JSON.parse(readFileSync('src/scenario/python-answers.json'));
const sum = (values) => values.reduce((a, b) => a + (b ?? 0), 0);
const allOff = (fuel, supplier) => answers[fuel.id].find((a) => a.supplier === supplier && a.fall === 100 && a.replaced === 100);

test('the picture grows with a big screen and stays as it is on a small one', () => {
  const scale = (width, height) => arrange(linesFor(fuels[0]), width, height).scale;
  expect([scale(360, 520), scale(802, 660), scale(3000, 2000)]).toEqual([1, 1, 1.5]);
  expect(scale(1127, 1002)).toBeCloseTo(1.43, 2);
});

describe.each(fuels)('$label', (fuel) => {
  const picture = linesFor(fuel);
  const { total, lines } = picture;

  test('the widths add up to everything India imported', () => {
    const { pixelsPerTonne } = arrange(picture, 860, 620);
    expect(total).toBeCloseTo(sum(fuel.suppliers.map((s) => s.tonnes)) + (fuel.unspecified?.tonnes ?? 0), 2);
    expect(sum(lines.map((line) => line.tonnes * pixelsPerTonne))).toBeCloseTo(total * pixelsPerTonne, 6);
    expect(sum(lines.map((line) => daysOf(line.tonnes, total)))).toBeCloseTo(365, 6);
  });

  test('nine sellers have a line, largest first, and the rest share one', () => {
    expect(lines.map((line) => line.name)).toEqual(
      [...fuel.suppliers.slice(0, 9).map((s) => s.country), `${fuel.suppliers.length - 9} smaller sellers`]);
    expect(lines.filter((line) => !line.switchable)).toHaveLength(1);
  });

  test('the extra lines carry exactly what is replaced', () => {
    for (const { name } of lines.slice(0, 9)) {
      const answer = allOff(fuel, name);
      expect(Math.abs(sum(lines.map((line) => extraTonnes(line, answer))) - answer.replacedTonnes)).toBeLessThan(1);
    }
  });

  test.each([[860, 620], [860, 520], [360, 520], [1127, 1002]])('no label is cut off or touches another at %i x %i', (width, height) => {
    const labels = arrange(picture, width, height).places.map((place) => place.label);
    labels.forEach((a, n) => {
      expect(a.x - a.width / 2, a.text).toBeGreaterThanOrEqual(0);
      expect(a.x + a.width / 2, a.text).toBeLessThanOrEqual(width);
      expect(a.y - a.height / 2, a.text).toBeGreaterThanOrEqual(0);
      expect(a.y + a.height / 2, a.text).toBeLessThanOrEqual(height);
      for (const b of labels.slice(n + 1)) {
        const apart = Math.max(Math.abs(a.x - b.x) - (a.width + b.width) / 2, Math.abs(a.y - b.y) - (a.height + b.height) / 2);
        expect(apart, `${a.text} and ${b.text}`).toBeGreaterThanOrEqual(0);
      }
    });
  });

  test('neighbouring lines stay apart outside India, whoever is off', () => {
    const { centre, hub, pixelsPerTonne, places } = arrange(picture, 860, 620);
    const angles = places.map(({ start }) => Math.atan2(start.y - centre.y, start.x - centre.x));
    for (const off of [null, ...lines.slice(0, 9).map((line) => line.name)]) {
      const answer = off && allOff(fuel, off);
      const halves = lines.map((line) => (line.name === off ? 0 : ((line.tonnes + extraTonnes(line, answer)) * pixelsPerTonne) / 2));
      lines.forEach((line, n) => {
        const next = (n + 1) % lines.length;
        const between = (angles[next] - angles[n] + 4 * Math.PI) % (2 * Math.PI);
        // Two lines from one centre stop overlapping at this distance from it.
        const apartFrom = Math.hypot(halves[n], (halves[next] + halves[n] * Math.cos(between)) / Math.sin(between));
        expect(apartFrom, `${line.name} and ${lines[next].name} without ${off}`).toBeLessThanOrEqual(hub);
      });
    }
  });
});

test('fuel from a country that is not named counts, and the label says so', () => {
  const seller = (country, tonnes) => ({ country, tonnes });
  const unspecified = { tonnes: 10, usdMillion: 1 };
  const few = linesFor({ suppliers: [seller('Oman', 90)], unspecified });
  expect(few.total).toBe(100);
  expect(few.lines[1]).toMatchObject({ name: 'Country not named', tonnes: 10, switchable: false });

  const many = linesFor({ suppliers: Array.from({ length: 11 }, (_, n) => seller(`C${n}`, 5)), unspecified });
  expect(many.lines.at(-1)).toMatchObject({ name: '2 smaller sellers + country not named', tonnes: 20 });
  expect(extraTonnes(many.lines.at(-1), { extra: { C9: 3, C10: 4 } })).toBe(7);
});

test('a very small amount never reads as 0 days', () => {
  expect([0.2, 0.6, 1.4, 130.02].map(daysText)).toEqual(['under 1 day', '1 day', '1 day', '130 days']);
  expect([0.2, 1, 28.4].map(extraText)).toEqual(['+ under 1 day', '+1 day', '+28 days']);
});

test('long names are broken between words', () => {
  expect(wrap('United Arab Emirates', 13)).toEqual(['United Arab', 'Emirates']);
  expect(wrap('Mozambique', 5)).toEqual(['Mozambique']);
});
