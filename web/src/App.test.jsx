import { cleanup, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, expect, test, vi } from 'vitest';
import App from './App.jsx';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

test('shows the fuels from the exported file', async () => {
  vi.stubGlobal('fetch', async (url) => new Response(readFileSync(`public/${url.replace(/^\.?\//, '')}`)));
  render(<App />);
  expect(await screen.findByText('Crude oil: 41 countries')).toBeTruthy();
});

test('says so when the figures cannot be loaded', async () => {
  vi.stubGlobal('fetch', async () => new Response('', { status: 404 }));
  render(<App />);
  expect((await screen.findByRole('alert')).textContent).toContain('could not be loaded');
});
