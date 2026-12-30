// The sums and words behind "How we checked", from `checks` in proof.json.
import { monthInText } from './text.js';

const MONTHS_IN_YEAR = 12;
const DAYS_IN_YEAR = 365;

/** An Indian financial year ends in March, and the records start partway through one: the months held are its last ones. */
export function monthsHeld(yearAfter, count) {
  const endYear = Number(yearAfter.slice(0, 4));
  const first = monthInText(`${endYear}-${4 - count}`).split(' ')[0];
  return `${first} to ${monthInText(`${endYear}-03`)}`;
}

/** One slot for each month of a financial year, April first. `true` where the records hold it. */
export const monthSlots = (held) => Array.from({ length: MONTHS_IN_YEAR }, (_, i) => i >= MONTHS_IN_YEAR - held);

export function readCoal({ month, months, usdPerTonne, tonnes }) {
  const odd = months.indexOf(month);
  const others = (values) => values.filter((_, i) => i !== odd);
  return {
    odd,
    price: usdPerTonne[odd],
    lowestOther: Math.min(...others(usdPerTonne)),
    highestOther: Math.max(...others(usdPerTonne)),
    mostOther: Math.max(...others(tonnes)),
    tonnes: tonnes[odd],
  };
}

export function readOil({ years }) {
  const latest = years.at(-1);
  const higher = latest.gap > 0 ? 'TradeStat' : 'PPAC';
  return { latest, higher, earlier: years.slice(0, -1), days: Math.round((Math.abs(latest.gap) / latest.tradeStat) * DAYS_IN_YEAR) };
}

/** "2.8 million tonnes in 2023-24, with PPAC higher" */
export const gapInText = ({ year, gap }) => `${Math.abs(gap).toFixed(1)} million tonnes in ${year}, with ${gap > 0 ? 'TradeStat' : 'PPAC'} higher`;
