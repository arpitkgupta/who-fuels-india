// The same arithmetic as cut() in src/analytics/scenario.py, step by step as in docs/data.md.
const sum = (values) => values.reduce((total, value) => total + value, 0);

/** What if `supplier` sold `fall` % less, `replaced` % of it came from the others, and prices rose by `priceRise` %? */
export function cut(fuel, supplier, { fall = 100, replaced = 100, priceRise = 0 } = {}) {
  const own = fuel.suppliers.find((s) => s.country === supplier);
  if (!own) throw new Error(`${supplier} does not sell India ${fuel.label}`);
  const named = fuel.suppliers.filter((s) => s !== own);
  const others = fuel.unspecified ? [...named, fuel.unspecified] : named; // counts in totals, but never fills a gap

  const lost = own.tonnes * fall / 100;
  const replacedTonnes = lost * replaced / 100;
  const total = own.tonnes + sum(others.map((s) => s.tonnes));
  const rest = sum(named.map((s) => s.tonnes));

  const extra = {};
  let withinBest = 0;
  for (const s of named) {
    extra[s.country] = s.tonnes / rest * replacedTonnes;
    withinBest += Math.min(extra[s.country], Math.max(0, s.bestYearTonnes - s.tonnes));
  }

  const bill = own.usdMillion + sum(others.map((s) => s.usdMillion));
  const newBill = (bill - own.usdMillion * fall / 100 + own.elsewhereUsdMillion * fall / 100 * replaced / 100) * (1 + priceRise / 100);

  return {
    supplier, fall, replaced, priceRise, lost, replacedTonnes,
    days: lost / total * 365,
    rise: replacedTonnes / rest * 100,
    covered: replacedTonnes > 0 ? withinBest / replacedTonnes * 100 : null,
    bill, newBill, extra,
  };
}
