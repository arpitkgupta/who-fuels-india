import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import proof from '../../public/data/proof.json';
import HowWeChecked from './HowWeChecked.jsx';
import { monthsHeld, readCoal, readOil } from './checks.js';

afterEach(cleanup);
const { partYear, southAfricanCoal, oilSources } = proof.checks;

test('the 1,173% is always shown as the wrong answer', () => {
  render(<HowWeChecked checks={proof.checks} />);
  expect(screen.getByRole('heading', { name: 'Wrong: 1,173%' }).querySelector('del').textContent).toBe('1,173%');
});

test('the wrong answer comes from a year whose records start partway through', () => {
  expect((partYear.tonnes / partYear.tonnesYearBefore - 1) * 100).toBeCloseTo(partYear.wrongChangePercent, 1);
  expect(partYear.monthsHeldInYearBefore).toBeLessThan(12);
  expect(monthsHeld(partYear.year, partYear.monthsHeldInYearBefore)).toBe('January to March 2017');
});

test('the odd month of coal is still far below its neighbours in price, and far above them in weight', () => {
  const coal = readCoal(southAfricanCoal);
  expect(coal.price).toBeLessThan(coal.lowestOther / 2);
  expect(coal.tonnes).toBeGreaterThan(coal.mostOther * 3);
  expect(southAfricanCoal.aboveCoalDirectoryMillionTonnes).toBeGreaterThan(0);
});

test('the two oil counts still disagree, and by more than they used to', () => {
  const { latest, higher, earlier } = readOil(oilSources);
  expect(latest.tradeStat - latest.ppac).toBeCloseTo(latest.gap, 2);
  expect(higher).toBe('TradeStat');
  for (const { gap } of earlier) expect(Math.abs(gap)).toBeLessThan(Math.abs(latest.gap) / 2);
});

test('"Three things the checks turned up"', () => {
  render(<HowWeChecked checks={proof.checks} />);
  expect(screen.getAllByRole('article')).toHaveLength(3);
});
