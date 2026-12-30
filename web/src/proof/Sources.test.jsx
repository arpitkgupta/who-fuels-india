import { cleanup, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, expect, test } from 'vitest';
import Sources from './Sources.jsx';

afterEach(cleanup);

test('every link is an official page listed in the source register', () => {
  const register = readFileSync('../docs/source_register.md', 'utf8');
  render(<Sources />);
  for (const link of screen.getAllByRole('link')) {
    expect(register).toContain(`(${link.getAttribute('href')})`);
    expect(new URL(link.href).hostname).toMatch(/\.gov\.in$/);
  }
});
