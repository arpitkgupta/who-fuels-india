import { expect, test } from 'vitest';
import data from '../../public/data/what_if.json';
import { cut } from './cut.js';
import answers from './python-answers.json';

// Python's answers are saved with this many decimals, so they can differ by half of the last one.
const DECIMALS = { lost: 3, replacedTonnes: 3, days: 6, rise: 6, covered: 6, bill: 4, newBill: 4 };
const same = (key, mine, python) => Math.abs(mine - python) <= 0.51 * 10 ** -DECIMALS[key] + 1e-9 * Math.abs(python);

test.each(data.fuels)('gives the same answers as Python: $id', (fuel) => {
  expect(answers[fuel.id].length).toBe(fuel.suppliers.length * 5);
  for (const python of answers[fuel.id]) {
    const mine = cut(fuel, python.supplier, python);
    const about = `${python.supplier} ${python.fall}/${python.replaced}/${python.priceRise}`;
    for (const key of Object.keys(DECIMALS).filter((k) => k !== 'covered')) {
      expect(same(key, mine[key], python[key]), `${about} ${key}: ${mine[key]} and ${python[key]}`).toBe(true);
    }
    if (python.covered === null) expect(mine.covered).toBeNull();
    else {
      // Some sellers shipped only a few kilos. There, a rounding speck of a billionth of a tonne shows up in the percentage.
      const speck = 1e-7 / mine.replacedTonnes * 100;
      expect(Math.abs(mine.covered - python.covered), `${about} covered`).toBeLessThan(1e-6 + speck);
    }
    expect(Object.keys(mine.extra).sort()).toEqual(Object.keys(python.extra).sort());
    for (const [country, tonnes] of Object.entries(python.extra)) expect(Math.abs(mine.extra[country] - tonnes), `${about} ${country}`).toBeLessThan(0.00051);
  }
});

const supplier = (country, tonnes, usdMillion, bestYearTonnes) => ({ country, tonnes, usdMillion, bestYearTonnes });

test('imports without a country count in the total but never fill the gap', () => {
  const fuel = {
    label: 'Test', suppliers: [supplier('A', [50, 0], [5, 0], 50), supplier('B', [20, 20], [2, 2], 45)],
    unspecified: { tonnes: [10, null], usdMillion: [1, null] },
  };
  const result = cut(fuel, 'A');
  expect(result.days).toBeCloseTo(50 / 100 * 365);
  expect(result.extra).toEqual({ B: 50 });
  expect(result.covered).toBeCloseTo(10);
  expect(result.newBill).toBeCloseTo(result.bill);
});

test('uses the usual price for a month when nobody else sold any', () => {
  const fuel = { label: 'Test', suppliers: [supplier('A', [10, 10], [1, 1], 20), supplier('B', [null, 10], [null, 3], 10)], unspecified: null };
  expect(cut(fuel, 'A').newBill).toBeCloseTo(3 + 20 * 0.3);
});

test('refuses a country that is not a seller', () => {
  expect(() => cut(data.fuels[0], 'Atlantis')).toThrow('Atlantis');
});
