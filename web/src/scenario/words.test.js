import { expect, test } from 'vitest';
import data from '../../public/data/what_if.json';
import { cut } from './cut.js';
import { inWords } from './words.js';

const oil = data.fuels[0];
const say = (supplier, settings, fuel = oil) => inWords(fuel, cut(fuel, supplier, settings));
const headline = (w) => w.before + w.days + w.after;

test('a country that stops selling', () => {
  const words = say('Russia');
  expect(headline(words)).toBe('Without Russia, 130 days of oil imports are gone.');
  expect(words.gap).toBe('To fill the gap, every other seller would have to sell India 55% more.');
  expect(words.record).toContain('About 59% of that');
});

test('names that need "the"', () => {
  expect(headline(say('United Arab Emirates'))).toMatch(/^Without the United Arab Emirates, 51 days/);
});

test('nobody fills the gap', () => {
  const words = say('Russia', { replaced: 0 });
  expect(words.gap).toContain('goes without it');
  expect(words.record).toBeNull();
  expect(words.bill).toMatch(/less fuel, not a saving/);
});

test('a price rise makes the bill rise', () => {
  expect(say('Russia', { priceRise: 30 }).bill).toMatch(/^If prices rose 30%, India's yearly bill would rise by US\$ \d+ billion/);
});

test('a part of the sales, and a part of the gap', () => {
  const words = say('Russia', { fall: 50, replaced: 60 });
  expect(headline(words)).toBe('If Russia sold 50% less, 65 days of oil imports would be gone.');
  expect(words.gap).toMatch(/^To fill 60% of the gap/);
});

test('a very small supplier never reads as zero', () => {
  const words = say('South Africa');
  expect(headline(words)).toBe('Without South Africa, less than a day of oil imports is gone.');
  expect(words.gap).toContain('less than 1% more');
  expect(words.bill).toBe("If prices stayed the same, India's yearly bill would hardly change: by less than US$ 0.1 billion.");
});

test('no sentence shows a broken number for any seller', () => {
  for (const fuel of data.fuels) {
    for (const { country } of fuel.suppliers) {
      for (const replaced of [0, 100]) {
        const words = say(country, { replaced }, fuel);
        expect(Object.values(words).join(' '), `${fuel.id} ${country}`).not.toMatch(/NaN|undefined|Infinity|\b0 days|US\$ 0\.0/);
      }
    }
  }
});
