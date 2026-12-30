import { expect, test } from 'vitest';
import data from '../public/data/what_if.json';
import { readAddress, writeAddress } from './address.js';
import { linesFor } from './flow/layout.js';

const { fuels } = data;

test('an address leads back to the same view for every line that can be switched off', () => {
  for (const fuel of fuels) {
    for (const off of [null, ...linesFor(fuel).lines.filter((l) => l.switchable).map((l) => l.name)]) {
      const view = { fuelId: fuel.id, off };
      expect(readAddress(writeAddress(view, fuels), fuels)).toEqual(view);
    }
  }
});

test.each(['', '?', '?fuel=plutonium', '?without=Atlantis', '?without=%E0%A4%A', '?fuel=&without=', '?without=Norway'])('a bad address %j opens the usual view', (search) => {
  expect(readAddress(search, fuels)).toEqual({ fuelId: 'crude_oil', off: null });
});

test('a country that does not sell that fuel is ignored', () => {
  expect(readAddress('?fuel=coking_coal&without=Qatar', fuels)).toEqual({ fuelId: 'coking_coal', off: null });
});
