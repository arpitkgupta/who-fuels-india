// What the pages say about one real fall, worked out from an entry of realFalls in proof.json.
import { countryInText } from '../scenario/words.js';
import { atStart, fuelInText, millions } from './text.js';

const SHOWN = 6;

const largest = (list, value) => list.reduce((best, item) => (value(item) > value(best) ? item : best));

export function readFall(fall) {
  const { suppliers } = fall;
  const byGain = suppliers.toSorted((a, b) => b.actualTonnes - a.actualTonnes);
  return {
    lost: fall.soldBeforeTonnes - fall.soldAfterTonnes,
    gains: byGain.slice(0, SHOWN).filter((s) => s.actualTonnes > 0),
    expectedMost: largest(suppliers, (s) => s.expectedTonnes),
    addedMost: byGain[0],
    worstMiss: largest(suppliers, (s) => Math.abs(s.actualTonnes - s.expectedTonnes)),
  };
}

export const guessedRight = (fall) => {
  const { expectedMost, addedMost } = readFall(fall);
  return expectedMost.country === addedMost.country;
};

export function fallInWords(fall) {
  const { lost, expectedMost, addedMost, worstMiss } = readFall(fall);
  const expected = countryInText(expectedMost.country);
  const missed = countryInText(worstMiss.country);
  return {
    loss: `${atStart(countryInText(fall.country))} sold India ${millions(lost)} million tonnes less ${fuelInText(fall.fuel)}: `
      + `${millions(fall.soldAfterTonnes)} million, after ${millions(fall.soldBeforeTonnes)} million the year before.`,
    score: `${Math.round(fall.rightPercent)}%`,
    most: guessedRight(fall)
      ? `It expected ${expected} to add most, and ${expected} did.`
      : `It expected ${expected} to add most. In fact ${countryInText(addedMost.country)} did.`,
    miss: `Its biggest miss was ${missed}: ${millions(worstMiss.expectedTonnes)} million tonnes more expected, `
      + `${millions(worstMiss.actualTonnes)} million ${worstMiss.actualTonnes < 0 ? 'less' : 'more'} in fact.`,
  };
}
