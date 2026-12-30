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

test('imports without a country count in the total but never fill the gap', () => {
  const supplier = (country, tonnes, usdMillion, elsewhereUsdMillion, bestYearTonnes) => ({ country, tonnes, usdMillion, elsewhereUsdMillion, bestYearTonnes });
  const fuel = { label: 'Test', suppliers: [supplier('A', 50, 5, 6, 50), supplier('B', 40, 4, 4, 45)], unspecified: { tonnes: 10, usdMillion: 1 } };
  const result = cut(fuel, 'A');
  expect(result.days).toBeCloseTo(50 / 100 * 365);
  expect(result.extra).toEqual({ B: 50 });
  expect(result.covered).toBeCloseTo(10);
  expect([result.bill, result.newBill]).toEqual([10, 11]);
});

test('refuses a country that is not a seller', () => {
  expect(() => cut(data.fuels[0], 'Atlantis')).toThrow('Atlantis');
});
