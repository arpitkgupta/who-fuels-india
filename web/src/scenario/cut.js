// The same arithmetic as cut() in src/analytics/scenario.py, step by step as in docs/data.md.
const sum = (values) => values.reduce((total, value) => total + (value ?? 0), 0);

/** What if `supplier` sold `fall` % less, `replaced` % of it came from the others, and prices rose by `priceRise` %? */
export function cut(fuel, supplier, { fall = 100, replaced = 100, priceRise = 0 } = {}) {
  const own = fuel.suppliers.find((s) => s.country === supplier);
  if (!own) throw new Error(`${supplier} does not sell India ${fuel.label}`);
  const named = fuel.suppliers.filter((s) => s !== own);
  const others = fuel.unspecified ? [...named, fuel.unspecified] : named; // counts in totals, but never fills a gap

  const lost = sum(own.tonnes) * fall / 100;
  const replacedTonnes = lost * replaced / 100;
  const total = sum(own.tonnes) + sum(others.map((s) => sum(s.tonnes)));
  const rest = sum(named.map((s) => sum(s.tonnes)));

  const extra = {};
  let withinBest = 0;
  for (const s of named) {
    const now = sum(s.tonnes);
    extra[s.country] = now / rest * replacedTonnes;
    withinBest += Math.min(extra[s.country], Math.max(0, s.bestYearTonnes - now));
  }

  const ownBill = sum(own.usdMillion);
  const bill = ownBill + sum(others.map((s) => sum(s.usdMillion)));
  const newBill = (bill - ownBill * fall / 100 + costElsewhere(own, others) * fall / 100 * replaced / 100) * (1 + priceRise / 100);

  return {
    supplier, fall, replaced, priceRise, lost, replacedTonnes,
    days: lost / total * 365,
    rise: replacedTonnes / rest * 100,
    covered: replacedTonnes > 0 ? withinBest / replacedTonnes * 100 : null,
    bill, newBill, extra,
  };
}

/** US$ million for the supplier's cargoes at what the others charged in the same month. */
function costElsewhere(own, others) {
  const usualPrice = sum(others.map((s) => sum(s.usdMillion))) / sum(others.map((s) => sum(s.tonnes)));
  return sum(own.tonnes.map((tonnes, month) => {
    const sold = sum(others.map((s) => s.tonnes[month]));
    const price = sold > 0 ? sum(others.map((s) => s.usdMillion[month])) / sold : usualPrice;
    return (tonnes ?? 0) * price;
  }));
}
