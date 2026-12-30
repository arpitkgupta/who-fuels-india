import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { afterEach, expect, test, vi } from 'vitest';
import Ending from './Ending.jsx';
import Story from './Story.jsx';

const read = (name) => JSON.parse(readFileSync(`public/data/${name}.json`));
const story = read('story');
const { fuels } = read('what_if');
afterEach(cleanup);

test('the links back ask for a fuel and a seller that the picture has', () => {
  const onTry = vi.fn();
  render(<><Story story={story} onTry={onTry} /><Ending onTry={onTry} /></>);
  for (const name of ['Switch Russia off today', 'Switch Qatar’s gas off today', 'Go back and switch one off']) fireEvent.click(screen.getByRole('button', { name }));
  const asked = onTry.mock.calls.map(([call]) => call);
  expect(asked).toEqual([{ fuelId: 'crude_oil', off: 'Russia' }, { fuelId: 'lng', off: 'Qatar' }, { fuelId: 'crude_oil', off: null }]);
  for (const { fuelId, off } of asked.slice(0, 2)) {
    expect(fuels.find((f) => f.id === fuelId).suppliers.map((s) => s.country)).toContain(off);
  }
});

test('without a way back, there are no links and no ending', () => {
  render(<><Story story={story} /><Ending><p>The sources</p></Ending></>);
  expect(screen.getByText('The sources')).toBeTruthy();
  expect(screen.queryByRole('button')).toBeNull();
  expect(screen.queryByText(/miss most/)).toBeNull();
});
