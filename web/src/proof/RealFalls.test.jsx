import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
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

test('the words fit a wrong guess, a right guess and a seller that sold less', () => {
  expect(fallInWords(fallOf('Qatar')).most).toBe('It expected the United States to add most. In fact Oman did.');
  expect(fallInWords(fallOf('Iran')).most).toBe('It expected Iraq to add most, and Iraq did.');
  expect(fallInWords(fallOf('Iran')).miss).toMatch(/^Its biggest miss was Kazakhstan: .* more in fact\.$/);
  expect(fallInWords(fallOf('Iraq')).miss).toMatch(/^Its biggest miss was Saudi Arabia: .* less in fact\.$/);
});

test('shows one fall at a time, and its six largest gains as a table', () => {
  render(<RealFalls proof={proof} />);
  expect(screen.getAllByRole('table')).toHaveLength(1);
  fireEvent.click(screen.getByRole('button', { name: 'Iraq’s crude oil' }));
  expect(screen.getByRole('button', { name: 'Iraq’s crude oil' }).getAttribute('aria-pressed')).toBe('true');
  const rows = screen.getAllByRole('row').slice(1).map((r) => r.textContent);
  expect(rows).toHaveLength(6);
  expect(rows[0]).toBe('the United Arab Emirates8.33.5');
  expect(screen.getByText(/November 2025 to October 2026, against November 2024 to October 2025/)).toBeTruthy();
});
