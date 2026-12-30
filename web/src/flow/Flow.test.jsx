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

test('the loss comes first, then a pause, then the others grow', () => {
  render(<Page />);
  press('Russia');
  expect(reads('Russia')).toBe('Russia off');
  wait(1000);
  expect(reads('United Arab')).toBe('United Arab Emirates 51 days');
  expect(glow()).toBeCloseTo((1 - 130.02 / 365) ** 2, 3);
  expect(document.querySelector('.flow-extra')).toBeNull();
  wait(1500);
  expect(reads('United Arab')).toBe('United Arab Emirates +28 days');
  expect(document.querySelectorAll('.flow-extra')).toHaveLength(9);
  expect(glow()).toBe(1);
  expect(vi.getTimerCount()).toBe(0);
});

test('pressing again brings the country back', () => {
  render(<Page />);
  press('Russia');
  wait(3000);
  press('Russia');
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
