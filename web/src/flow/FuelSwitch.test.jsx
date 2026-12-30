import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { useState } from 'react';
import { afterEach, expect, test } from 'vitest';
import Flow from './Flow.jsx';
import FuelSwitch from './FuelSwitch.jsx';

const { fuels } = JSON.parse(readFileSync('public/data/what_if.json'));
afterEach(cleanup);

function Page() {
  const [id, setId] = useState('crude_oil');
  return (
    <>
      <FuelSwitch fuels={fuels} current={id} onChange={setId} />
      <Flow fuel={fuels.find((fuel) => fuel.id === id)} result={null} />
    </>
  );
}

test.each([
  ['Oil', 'Russia 130 days', '32 smaller'],
  ['Gas', 'United States 73 days', '11 smaller'],
  ['Coking coal', 'Australia 142 days', '3 smaller'],
  ['Other coal', 'Indonesia 191 days', '16 smaller'],
])('%s shows its own sellers', (name, largest, others) => {
  render(<Page />);
  fireEvent.click(screen.getByRole('button', { name }));
  expect(screen.getByRole('button', { name, pressed: true })).toBeTruthy();
  expect(screen.getAllByRole('button', { pressed: true })).toHaveLength(1);
  expect(document.querySelector('.flow-label').textContent.replace(/\s+/g, ' ')).toBe(largest);
  expect(screen.getByText(new RegExp(`^${others}`))).toBeTruthy();
});
