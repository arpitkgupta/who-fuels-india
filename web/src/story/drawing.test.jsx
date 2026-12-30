import { act, cleanup, render } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import Story from './Story.jsx';
import { penAt, valueAt } from './drawing.js';
import { crudeFigures } from './figures.js';

const story = JSON.parse(readFileSync('public/data/story.json'));
const { before, now } = crudeFigures(story.crudeShares);

let seen; // tells a chart how much of it is on the screen
beforeEach(() => {
  vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] });
  seen = new Map();
  vi.stubGlobal('IntersectionObserver', class {
    constructor(callback) { this.callback = callback; }
    observe(element) {
      seen.set(element, (ratio) => act(() => this.callback([{ intersectionRatio: ratio, intersectionRect: { height: 0 }, rootBounds: { height: 800 } }])));
    }
    disconnect() { this.callback = () => {}; }
  });
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.useRealTimers(); });

const russia = () => document.querySelector('.part-russia .picture');
const words = () => [...document.querySelectorAll('h2, p, figcaption, table')].map((e) => e.textContent);
const pass = (ms) => act(() => vi.advanceTimersByTime(ms));

function finishedStory() {
  const { IntersectionObserver } = window;
  vi.stubGlobal('IntersectionObserver', undefined);
  const { container, unmount } = render(<Story story={story} />);
  const finished = { charts: [...container.querySelectorAll('svg')].map((svg) => svg.innerHTML.replace(/_r_\w+_/g, '')), words: words() };
  unmount();
  vi.stubGlobal('IntersectionObserver', IntersectionObserver);
  return finished;
}

test('a line chart waits, draws once when it is reached, and ends as the finished chart', () => {
  const finished = finishedStory();
  render(<Story story={story} />);
  expect(russia().querySelectorAll('.not-yet')).toHaveLength(4); // 2%, 21%, 36% and the names
  expect(words()).toEqual(finished.words);

  const reach = seen.get(russia());
  reach(0.4);
  pass(5000);
  expect(russia().querySelectorAll('.not-yet')).toHaveLength(4);

  reach(0.8);
  pass(1100); // the stop where the rise begins
  expect(russia().querySelectorAll('.not-yet')).toHaveLength(3);
  pass(4000);
  expect(russia().querySelector('svg').innerHTML).toBe(finished.charts[2]);

  reach(0);
  reach(0.8);
  pass(100);
  expect(russia().querySelector('svg').innerHTML).toBe(finished.charts[2]);
});

test('nothing waits with reduced motion, or when the chart is already on the screen', () => {
  vi.stubGlobal('matchMedia', () => ({ matches: true }));
  render(<Story story={story} />);
  expect(document.querySelectorAll('.not-yet, .waiting')).toHaveLength(0);
  cleanup();

  vi.stubGlobal('matchMedia', () => ({ matches: false }));
  vi.spyOn(Element.prototype, 'getBoundingClientRect').mockReturnValue({ top: 100, bottom: 600 });
  render(<Story story={story} />);
  expect(document.querySelectorAll('.not-yet, .waiting')).toHaveLength(0);
  vi.restoreAllMocks();
});

test('the pen stops exactly where the data says, and ends on the last point', () => {
  const runs = [{ to: before.index, takes: 1000, hold: 350 }, { to: now.index, takes: 1600 }];
  expect([0, 1000, 1349, 2950, 9999].map((ms) => penAt(ms, runs))).toEqual([0, before.index, before.index, now.index, now.index]);
  expect(valueAt([10, 20, 40], 1.5)).toBe(30);
  expect(valueAt([10, 20, 40], 2)).toBe(40);
});
