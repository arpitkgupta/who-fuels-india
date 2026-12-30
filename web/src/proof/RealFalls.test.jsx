import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import proof from '../../public/data/proof.json';
import RealFalls from './RealFalls.jsx';
import { fallInWords, guessedRight, readFall } from './realFalls.js';

afterEach(cleanup);
const fallOf = (country) => proof.realFalls.find((f) => f.country === country);

test('the data still supports "weak on who fills the gap"', () => {
  const wrong = proof.realFalls.filter((f) => !guessedRight(f)).length;
  expect(wrong).toBeGreaterThan(proof.realFalls.length / 2);
  for (const fall of proof.realFalls) {
    expect(fall.rightPercent).toBeLessThan(70);
    expect(fall.soldAfterTonnes).toBeLessThan(fall.soldBeforeTonnes);
  }
});

test('the score is the lost fuel that the rule gave to sellers that really gained', () => {
  for (const fall of proof.realFalls) {
    const right = fall.suppliers.reduce((sum, s) => sum + Math.max(0, Math.min(s.expectedTonnes, s.actualTonnes)), 0);
    expect((right / readFall(fall).lost) * 100).toBeCloseTo(fall.rightPercent, 1);
  }
});

test('the words fit a wrong guess and a right guess, and the chart shows the seller they name', () => {
  expect(fallInWords(fallOf('Qatar')).most).toBe('It expected the United States to add most. In fact Oman did.');
  expect(fallInWords(fallOf('Iran')).most).toBe('It expected Iraq to add most, and Iraq did.');
  for (const fall of proof.realFalls) {
    const { gains, expectedMost } = readFall(fall);
    expect(gains).toContain(expectedMost);
  }
});

test('shows one fall at a time, and its five largest gains as a table', () => {
  render(<RealFalls proof={proof} />);
  expect(screen.getAllByRole('table')).toHaveLength(1);
  fireEvent.click(screen.getByRole('button', { name: 'Iraq’s crude oil' }));
  expect(screen.getByRole('button', { name: 'Iraq’s crude oil' }).getAttribute('aria-pressed')).toBe('true');
  const rows = screen.getAllByRole('row').slice(1).map((r) => r.textContent);
  expect(rows).toHaveLength(5);
  expect(rows[0]).toBe('the United Arab Emirates8.33.5');
  expect(screen.getByText('38%').closest('p').textContent).toBe('The rule gave 38% of that to the right sellers.');
  expect(screen.getByText(/November 2025 to October 2026, against November 2024 to October 2025/)).toBeTruthy();
});

test('the bars wait for the visitor, and a choice shows them at once', () => {
  vi.stubGlobal('IntersectionObserver', class { observe() {} disconnect() {} });
  const { container } = render(<RealFalls proof={proof} />);
  expect(container.querySelector('.waiting .proof-really')).toBeTruthy();
  const first = container.querySelector('.proof-really');
  fireEvent.click(screen.getByRole('button', { name: 'Iran’s crude oil' }));
  expect(container.querySelector('.waiting')).toBeNull();
  expect(container.querySelector('.drawing .proof-really')).not.toBe(first); // new bars, so they run again
  vi.unstubAllGlobals();
});
