import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import App from './App.jsx';

const serveFiles = async (url) => new Response(readFileSync(`public/${url.replace(/^\.?\//, '')}`));
const headline = () => screen.getByRole('heading', { level: 1 }).textContent;

beforeEach(() => { window.history.replaceState(null, '', '/'); vi.stubGlobal('fetch', serveFiles); });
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
