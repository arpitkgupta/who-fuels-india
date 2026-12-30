import { linesFor } from './flow/layout.js';

// The page's address remembers the fuel and the switched-off country, so a link opens the same view.

/** What an address asks for. Anything unknown in it is ignored. */
export function readAddress(search, fuels) {
  const asked = new URLSearchParams(search);
  const fuel = fuels.find((f) => f.id === asked.get('fuel')) ?? fuels[0];
  const line = linesFor(fuel).lines.find((l) => l.switchable && l.name === asked.get('without')); // small sellers share a line
  return { fuelId: fuel.id, off: line?.name ?? null };
}

export function writeAddress({ fuelId, off }, fuels) {
  const parts = new URLSearchParams();
  if (fuelId !== fuels[0].id) parts.set('fuel', fuelId);
  if (off) parts.set('without', off);
  return parts.size ? `?${parts}` : '';
}
