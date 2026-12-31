import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import proof from '../public/data/proof.json';
import story from '../public/data/story.json';
import RealFalls from './proof/RealFalls.jsx';
import Story from './story/Story.jsx';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const onPhone = (yes) => vi.stubGlobal('matchMedia', (query) => ({ matches: yes && query.includes('max-width') }));
const page = () => render(<><Story story={story} /><RealFalls proof={proof} /></>);

test('a phone folds the small print away without losing any of it', () => {
  onPhone(false);
  const wide = page();
  expect(wide.container.querySelector('details')).toBeNull();
  const said = [...wide.container.querySelectorAll('p, figcaption')].map((p) => p.textContent.trim());
  cleanup();

  onPhone(true);
  const phone = page();
  expect(phone.container.querySelectorAll('details:not([open])')).toHaveLength(5);
  for (const words of said) expect(phone.container.textContent).toContain(words);
  expect(screen.getByText(/The records show the change/).closest('details')).toBeTruthy();
});
