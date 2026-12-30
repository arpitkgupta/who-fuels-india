import { cleanup, render, screen, within } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, expect, test } from 'vitest';
import Sources from './Sources.jsx';

afterEach(cleanup);

test('every source is an official page listed in the source register', () => {
  const register = readFileSync('../docs/source_register.md', 'utf8');
  render(<Sources />);
  for (const link of within(screen.getByRole('list')).getAllByRole('link')) {
    expect(register).toContain(`(${link.getAttribute('href')})`);
    expect(new URL(link.href).hostname).toMatch(/\.gov\.in$/);
  }
});
