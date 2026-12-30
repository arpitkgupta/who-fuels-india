import { cleanup, render, screen, within } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, expect, test } from 'vitest';
import Story from './Story.jsx';

const story = JSON.parse(readFileSync('public/data/story.json'));
afterEach(cleanup);

test('every part has a headline, a source and a table for screen readers', () => {
  render(<Story story={story} />);
  const parts = screen.getAllByRole('region');
  expect(parts).toHaveLength(4);
  for (const part of parts) {
    expect(within(part).getByRole('heading').textContent).not.toBe('');
    expect(part.querySelector('figcaption').textContent).toContain('Source: ');
    expect(within(part).getByRole('table').querySelectorAll('tbody tr').length).toBeGreaterThan(5);
  }
});

test('part years and provisional years are marked in the words, the chart and the table', () => {
  render(<Story story={story} />);
  const bill = screen.getAllByRole('region')[1];
  for (const { year, months } of story.bill.years.filter((y) => y.months < 12)) {
    expect(bill.querySelector('svg').textContent).toContain(`${months} months`);
    expect(bill.querySelector('figcaption').textContent).toContain(`${year} has ${months} months`);
    expect(within(bill).getByRole('rowheader', { name: `${year}, only ${months} months` })).toBeTruthy();
  }
  for (const { year } of story.dependency.years.filter((y) => y.provisional)) {
    expect(screen.getByRole('rowheader', { name: `${year}, provisional` })).toBeTruthy();
  }
});

test('no year is typed in, and the headlines follow the data', () => {
  // The same story twenty years later, with every amount at 37%.
  const later = JSON.parse(JSON.stringify(story), (key, value) => {
    if (typeof value === 'number' && key !== 'months') return value * 0.37;
    if (typeof value !== 'string' || !/^20\d\d-/.test(value)) return value;
    const start = Number(value.slice(0, 4)) + 20;
    return key === 'year' || value.length === 7 && Number(value.slice(5)) > 12 ? `${start}-${String(start + 1).slice(2)}` : `${start}-${value.slice(5)}`;
  });
  render(<Story story={later} />);
  // Piece by piece: joined together, "2041" and "2042" would seem to hold other years.
  const pieces = [...document.querySelectorAll('.story *')].flatMap((e) => [...e.childNodes]).filter((n) => n.nodeType === Node.TEXT_NODE);
  expect(pieces.map((n) => n.data).filter((text) => /\b20[12]\d/.test(text))).toEqual([]);
  expect(screen.getAllByRole('heading').map((h) => h.textContent.replaceAll('\u00a0', ' '))).toEqual([
    'Nine in ten barrels come from abroad.',
    'In 2045-46, that fuel cost US$ 65 billion.',
    'Russia went from almost nothing to first place.',
    'In one year, Qatar’s share of India’s LNG fell from 18% to 7%.',
  ]);
});

test('the note under the bill names a doubtful record, and says nothing when there is none', () => {
  const note = () => screen.getAllByRole('region')[1].querySelector('figcaption').textContent.replaceAll('\u00a0', ' ');
  render(<Story story={story} />);
  expect(note()).toContain('2023-24 includes a record of US$ 1.6 billion from Malaysia whose value looks far too high for its weight.');
  cleanup();
  render(<Story story={{ ...story, bill: { ...story.bill, doubtful: [] } }} />);
  expect(note()).not.toContain('too high');
});
