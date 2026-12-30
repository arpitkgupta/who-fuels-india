// The result in plain sentences. Figures are rounded here and nowhere else.
const FUEL = { crude_oil: 'oil', lng: 'LNG', coking_coal: 'coking coal', other_coal: 'other coal' };
const WITH_THE = ['Bahamas', 'DR Congo', 'Netherlands', 'Netherlands Antilles', 'Philippines', 'Republic of the Congo', 'United Arab Emirates', 'United Kingdom', 'United States'];

export const countryInText = (name) => (WITH_THE.includes(name) ? `the ${name}` : name);

export function daysInText(days) {
  const whole = Math.round(days);
  if (whole < 1) return 'less than a day';
  return whole === 1 ? '1 day' : `${whole} days`;
}

export function percentInText(percent) {
  if (percent < 1) return 'less than 1%';
  return `${Math.round(percent)}%`;
}

function dollars(million) {
  const billion = Math.abs(million) / 1000;
  if (billion < 0.1) return 'less than US$ 0.1 billion';
  return `US$ ${billion.toFixed(billion < 10 ? 1 : 0)} billion`;
}

/** Sentences for a result of cut(). `days` is separate so that the page can make it stand out. */
export function inWords(fuel, result) {
  const { supplier, fall } = result;
  const who = countryInText(supplier);
  return {
    before: fall === 100 ? `Without ${who}, ` : `If ${who} sold ${fall}% less, `,
    days: daysInText(result.days),
    after: ` of ${FUEL[fuel.id]} imports ${gone(result)}.`,
    gap: gap(result),
    record: result.covered === null ? null : record(result.covered),
    bill: bill(result),
  };
}

function gone({ days, fall }) {
  if (fall < 100) return 'would be gone';
  return Math.round(days) > 1 ? 'are gone' : 'is gone';
}

function gap({ rise, replaced }) {
  if (replaced === 0) return 'If nobody else sells more, India simply goes without it.';
  const part = replaced === 100 ? 'To fill the gap' : `To fill ${replaced}% of the gap`;
  return `${part}, every other seller would have to sell India ${percentInText(rise)} more.`;
}

function record(covered) {
  if (covered >= 99.5) return 'Each of them has sold India that much before, in its own best twelve months.';
  if (covered < 0.5) return 'None of them has sold India that much before, even in its best twelve months.';
  return `About ${percentInText(covered)} of that is within what they have sold before, each in its own best twelve months. The rest would be new.`;
}

function bill({ bill: before, newBill, replaced, priceRise }) {
  const change = newBill - before;
  const prices = priceRise > 0 ? `If prices rose ${priceRise}%` : 'If prices stayed the same';
  if (replaced < 100 && change < 0) return `${prices}, India would pay ${dollars(change)} less a year, but that is less fuel, not a saving.`;
  if (Math.abs(change) < 100) return `${prices}, India's yearly bill would hardly change: by ${dollars(change)}.`;
  return `${prices}, India's yearly bill would ${change > 0 ? 'rise' : 'fall'} by ${dollars(change)}.`;
}
