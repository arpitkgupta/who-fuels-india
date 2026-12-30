import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { useState } from 'react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import Flow from './Flow.jsx';

const { fuels } = JSON.parse(readFileSync('public/data/what_if.json'));
const answers = JSON.parse(readFileSync('src/scenario/python-answers.json'));
const [oil] = fuels;
const answer = (supplier, replaced = 100, fuel = oil) =>
  answers[fuel.id].find((a) => a.supplier === supplier && a.fall === 100 && a.replaced === replaced);

/** Stands in for the page: it remembers what is off and hands Python's answer to the picture. */
function Page({ fuel = oil, replaced = 100 }) {
  const [off, setOff] = useState(null);
  return <Flow fuel={fuel} result={off && { ...answer(off, replaced, fuel) }} onToggle={(name) => setOff(off === name ? null : name)} />;
}

/** The parts of a line that carry light, from 0 at the country to 1 at India. */
const lit = (n) => {
  const [first, second] = [...document.querySelectorAll(`#flow-lit-${n} rect`)].map((rect) => Number(rect.getAttribute('width')));
  const length = Number(document.querySelectorAll('.flow-now')[n].getAttribute('width'));
  return { atCountry: first / length, atIndia: second / length };
};
const extraReach = () => {
  const width = (kind) => Number(document.querySelector(`.flow-arrives:has(.flow-extra) ${kind}`)?.getAttribute('width') ?? 0);
  return width('.flow-extra') / (width('.flow-now') || 1);
};
const country = (name) => screen.getByRole('button', { name: new RegExp(`^${name}`) });
const reads = (name) => country(name).textContent.replace(/\s+/g, ' ');
const press = (name) => fireEvent.click(country(name));
const wait = (ms) => act(() => vi.advanceTimersByTime(ms));
const pressed = () => screen.getAllByRole('button', { pressed: true }).map((button) => button.textContent);
const glow = () => Number(document.querySelector('circle').getAttribute('opacity'));
const reduceMotion = () => vi.stubGlobal('matchMedia', () => ({ matches: true }));

beforeEach(() => vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] }));
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.useRealTimers(); });

test('nine countries can be switched and the shared line cannot', () => {
  render(<Page />);
  expect(screen.getAllByRole('button')).toHaveLength(9);
  expect(reads('Russia')).toBe('Russia 130 days');
  expect(screen.getByText(/32 smaller/).closest('button')).toBeNull();
});

test('the line runs dry from the country, then a pause, then extra fuel comes in from the others', () => {
  render(<Page />);
  press('Russia');
  expect(reads('Russia')).toBe('Russia off');
  wait(400);
  expect(lit(0).atCountry).toBe(0);
  expect(lit(0).atIndia).toBeGreaterThan(0.2);
  expect(lit(0).atIndia).toBeLessThan(0.8);
  wait(600);
  expect(lit(0)).toEqual({ atCountry: 0, atIndia: 0 });
  expect(reads('United Arab')).toBe('United Arab Emirates 51 days');
  expect(glow()).toBeCloseTo((1 - 130.02 / 365) ** 2, 3);
  expect(document.querySelector('.flow-extra')).toBeNull();
  wait(800);
  expect(reads('United Arab')).toBe('United Arab Emirates +28 days'); // the whole figure at once, never one on the way to it
  expect(extraReach()).toBeGreaterThan(0.1);
  expect(extraReach()).toBeLessThan(0.9);
  wait(700);
  expect(reads('United Arab')).toBe('United Arab Emirates +28 days');
  expect(document.querySelectorAll('.flow-extra')).toHaveLength(9);
  expect(glow()).toBe(1);
  expect(vi.getTimerCount()).toBe(0);
});

test('pressing again brings the country back, and its fuel starts from the country', () => {
  render(<Page />);
  press('Russia');
  wait(3000);
  press('Russia');
  wait(400);
  expect(lit(0).atCountry).toBeGreaterThan(0.2);
  expect(lit(0).atIndia).toBe(0);
  wait(3000);
  expect(screen.queryAllByRole('button', { pressed: true })).toHaveLength(0);
  expect(reads('Russia')).toBe('Russia 130 days');
  expect(reads('Iraq')).toBe('Iraq 32 days');
  expect(document.querySelectorAll('.flow-off, .flow-extra')).toHaveLength(0);
});

test('fast clicks during the movement end on the last one', () => {
  render(<Page />);
  for (const name of ['Russia', 'Iraq', 'Russia', 'Russia', 'Saudi Arabia']) { press(name); wait(250); }
  wait(3000);
  const afterFastClicks = document.body.innerHTML;
  expect(pressed()).toHaveLength(1);
  expect(reads('Saudi Arabia')).toBe('Saudi Arabia off');
  cleanup();

  render(<Page />);
  press('Saudi Arabia');
  wait(3000);
  expect(afterFastClicks).toBe(document.body.innerHTML);
});

test('an equal answer in a new object does not restart the movement', () => {
  const { rerender } = render(<Flow fuel={oil} result={null} />);
  for (let ms = 0; ms < 2400; ms += 200) {
    rerender(<Flow fuel={oil} result={{ ...answer('Russia') }} />);
    wait(200);
  }
  expect(reads('Iraq')).toBe('Iraq +18 days');
});

test('when nobody fills the gap, nobody grows and India stays dim', () => {
  render(<Page replaced={0} />);
  press('Russia');
  wait(3000);
  expect(reads('Iraq')).toBe('Iraq 32 days');
  expect(document.querySelector('.flow-extra')).toBeNull();
  expect(glow()).toBeCloseTo((1 - 130.02 / 365) ** 2, 3);
});

test('when the others step in later, they start at once', () => {
  const { rerender } = render(<Flow fuel={oil} result={answer('Russia', 0)} />);
  rerender(<Flow fuel={oil} result={answer('Russia')} />);
  wait(100);
  expect(reads('Iraq')).toBe('Iraq +18 days');
  wait(1000);
  expect(glow()).toBe(1);
  expect(vi.getTimerCount()).toBe(0);
});

test('a click in the middle never makes the light jump', () => {
  render(<Page />);
  const brightness = [glow()];
  for (const name of ['Russia', 'Iraq', 'Iraq', 'Russia', 'Russia', 'Saudi Arabia']) {
    press(name);
    for (let ms = 0; ms < 300; ms += 16) { wait(16); brightness.push(glow()); }
  }
  const jumps = brightness.slice(1).map((now, n) => Math.abs(now - brightness[n]));
  expect(Math.max(...jumps)).toBeLessThan(0.05);
});

test('with reduced motion the end shows at once', () => {
  reduceMotion();
  render(<Page />);
  press('Russia');
  expect(reads('Iraq')).toBe('Iraq +18 days');
  expect(vi.getTimerCount()).toBe(0);
});

test('clicking a line does the same as clicking its name', () => {
  reduceMotion();
  render(<Page />);
  const line = document.querySelector('.flow-switch .flow-touch');
  fireEvent.click(line);
  expect(reads('Russia')).toBe('Russia off');
  fireEvent.click(line);
  expect(reads('Russia')).toBe('Russia 130 days');
});

test('the pressed button keeps the focus while the picture moves', () => {
  render(<Page />);
  const button = country('Iraq');
  button.focus();
  press('Iraq');
  wait(1500);
  expect(document.activeElement).toBe(button);
  expect(button.isConnected).toBe(true);
});

test('leaving during the movement stops it', () => {
  const { unmount } = render(<Page />);
  press('Russia');
  wait(300);
  unmount();
  expect(vi.getTimerCount()).toBe(0);
});
