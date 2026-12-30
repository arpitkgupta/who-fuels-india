import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import App from './App.jsx';

// Stands in for the story's own links, which are tested with the story.
vi.mock('./story/Story.jsx', () => ({
  default: ({ onTry }) => <button type="button" onClick={() => onTry({ fuelId: 'lng', off: 'Qatar' })}>Try Qatar</button>,
}));

const serveFiles = async (url) => new Response(readFileSync(`public/${url.replace(/^\.?\//, '')}`));
const headline = () => screen.getByRole('heading', { level: 1 }).textContent;

beforeEach(() => { vi.stubGlobal('scrollTo', vi.fn()); window.history.replaceState(null, '', '/'); vi.stubGlobal('fetch', serveFiles); });
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

test('switching a country off changes the words and the address, and back again', async () => {
  render(<App />);
  const russia = await screen.findByRole('button', { name: /^Russia/ });
  expect(headline()).toBe('Who fuels India?');
  fireEvent.click(russia);
  expect(headline()).toBe('Without Russia, 130 days of oil imports are gone.');
  expect(window.location.search).toBe('?without=Russia');
  fireEvent.click(screen.getByRole('button', { name: 'Nobody does' }));
  expect(screen.getByText(/simply goes without it/)).toBeTruthy();
  fireEvent.click(russia);
  expect(headline()).toBe('Who fuels India?');
  expect(window.location.search).toBe('');
});

test('a link opens on its fuel and country, and changing fuel starts afresh', async () => {
  window.history.replaceState(null, '', '/?fuel=lng&without=Qatar');
  render(<App />);
  await screen.findByRole('button', { name: /^Qatar\s+off/, pressed: true });
  expect(headline()).toMatch(/^Without Qatar, 66 days of LNG/);
  fireEvent.click(screen.getByRole('button', { name: 'Oil' }));
  expect(headline()).toBe('Who fuels India?');
});

test('one missing file does not take the rest of the page down', async () => {
  vi.stubGlobal('fetch', async (url) => (url.includes('story') ? new Response('', { status: 404 }) : serveFiles(url)));
  render(<App />);
  expect((await screen.findByRole('alert')).textContent).toContain('could not be loaded');
  expect(await screen.findByRole('button', { name: /^Russia/ })).toBeTruthy();
});

test('pointing at a country, by mouse or keyboard, answers without switching anything', async () => {
  render(<App />);
  const russia = await screen.findByRole('button', { name: /^Russia/ });
  const answer = () => document.querySelector('.what-if-pointed').textContent;
  expect(answer()).toBe('');
  fireEvent.pointerEnter(russia);
  expect(answer()).toBe('Russia sells 130 of the 365 days of oil India imports in a year. Click to switch it off.');
  expect(document.querySelectorAll('.flow-line.flow-near')).toHaveLength(1);
  expect(screen.getByText(/of the 365 days/).closest('[aria-live]')).toBeNull();
  fireEvent.pointerLeave(russia);
  expect(answer()).toBe('');
  act(() => screen.getByRole('button', { name: /^United Arab/ }).focus());
  expect(answer()).toMatch(/^The United Arab Emirates sells 51 of/);
  fireEvent.pointerEnter(screen.getByText(/32 smaller/).parentElement);
  expect(answer()).toBe('32 smaller sellers together sell 45 of the 365 days of oil India imports in a year.');
  expect(headline()).toBe('Who fuels India?');
});

test('the number climbs to the exact figure, and the real text is there from the start', async () => {
  render(<App />);
  const russia = await screen.findByRole('button', { name: /^Russia/ });
  vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] });
  try {
    fireEvent.click(russia);
    const number = document.querySelector('h1 em');
    expect(number.dataset.counting).toBe('0 days');
    act(() => vi.advanceTimersByTime(400));
    expect(parseInt(number.dataset.counting, 10)).toBeGreaterThan(20);
    expect(parseInt(number.dataset.counting, 10)).toBeLessThan(110);
    expect(headline()).toBe('Without Russia, 130 days of oil imports are gone.');
    act(() => vi.advanceTimersByTime(500));
    expect(number.dataset.counting).toBeUndefined();
    fireEvent.click(screen.getByRole('button', { name: 'Nobody does' }));
    expect(number.dataset.counting).toBeUndefined();
  } finally { vi.useRealTimers(); }
});

test('Back shows what the address says', async () => {
  render(<App />);
  fireEvent.click(await screen.findByRole('button', { name: /^Russia/ }));
  window.history.pushState(null, '', '/?without=Russia#story'); // what "How India got here" does
  fireEvent.click(screen.getByRole('button', { name: 'Gas' }));
  expect(window.location.search).toBe('?fuel=lng');
  act(() => window.history.back());
  await waitFor(() => expect(headline()).toMatch(/^Without Russia/));
  expect(window.location.search).toBe('?without=Russia');
});

test('a jump down the page does not play the loss again', async () => {
  window.history.replaceState(null, '', '/?without=Russia');
  render(<App />);
  await screen.findByRole('button', { name: /^Russia/, pressed: true });
  act(() => { window.dispatchEvent(new PopStateEvent('popstate')); });
  expect(document.querySelector('h1 em').dataset.counting).toBeUndefined();
  expect(document.querySelector('.what-if-later')).toBeNull();
});

test('the note names Singapore only where it has its own line', async () => {
  render(<App />);
  expect(await screen.findByText(/Some may be trading hubs/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Coking coal' }));
  expect(screen.getByText(/Some, like Singapore, are trading hubs/)).toBeTruthy();
});

describe('a link in the story', () => {
  const press = async () => {
    render(<App />);
    await screen.findByRole('button', { name: /^Russia/ });
    fireEvent.click(await screen.findByRole('button', { name: 'Try Qatar' }));
  };

  test('waits until the picture is back in view, with the focus on the heading', async () => {
    let arrive;
    vi.stubGlobal('IntersectionObserver', class { constructor(tell) { arrive = () => tell([{ isIntersecting: true }]); } observe() {} disconnect() {} });
    await press();
    expect(headline()).toBe('Who fuels India?');
    expect(window.location.search).toBe('?fuel=lng');
    expect(document.activeElement).toBe(screen.getByRole('heading', { level: 1 }));
    expect(window.scrollTo).toHaveBeenCalledWith({ top: 0, behavior: 'smooth' });
    act(arrive);
    await waitFor(() => expect(headline()).toMatch(/^Without Qatar/), { timeout: 2000 });
    expect(document.activeElement).toBe(screen.getByRole('heading', { level: 1 }));
  });

  test('gives way to another choice made on the way', async () => {
    let arrive;
    vi.stubGlobal('IntersectionObserver', class { constructor(tell) { arrive = () => tell([{ isIntersecting: true }]); } observe() {} disconnect() {} });
    await press();
    act(arrive);
    fireEvent.click(screen.getByRole('button', { name: 'Oil' }));
    await new Promise((done) => { setTimeout(done, 900); });
    expect(headline()).toBe('Who fuels India?');
    expect(window.location.search).toBe('');
  });

  test('shows the end at once with reduced motion', async () => {
    vi.stubGlobal('matchMedia', () => ({ matches: true }));
    await press();
    expect(headline()).toMatch(/^Without Qatar, 66 days/);
    expect(window.scrollTo).toHaveBeenCalledWith({ top: 0, behavior: 'instant' });
  });
});
