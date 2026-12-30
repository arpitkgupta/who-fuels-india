// What to draw while the picture moves. After a click the line runs dry, then nothing happens for half a second, so that the
// loss is felt, and only then does the extra fuel come in from the others. Fuel always travels from the country to India.

export const LOSS = 800;
export const STILL = 500;
const GROW = 1000;

const ease = (part) => { const p = Math.min(1, Math.max(0, part)); return p * p * (3 - 2 * p); };
const between = (from, to, part) => from + (to - from) * part;
const betweenAll = (from, to, part) => from.map((value, n) => between(value, to[n], part));
const same = (a, b) => a.every((value, n) => value === b[n]);

/** How much of the loss has happened `ms` after the click, 0 to 1. The number in the headline climbs by it too. */
export const lossAt = (ms) => ease(ms / LOSS);

export const wantsNoMovement = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;

/** With nobody new to switch off, the extra fuel doesn't have to wait for a loss that has already happened. */
const growthStarts = (from, to) => (to.dark.every((dark, n) => same(dark, from.dark[n])) ? 0 : LOSS + STILL);

export const movementEnds = (from, to) => (to.filling ? growthStarts(from, to) + GROW : LOSS);

/**
 * What to draw `ms` after a click. Places along a line go from 0, the country, to 1, India. A state is:
 *   dark      for each line, the part without light, as [from, to]
 *   extra     for each line, its extra tonnes
 *   run       the part of every line that the extra fuel covers, as [from, to]
 *   filling   whether the others are selling more
 *   light     how bright India is, and `lightAfterLoss` how bright it is before the others help
 * Starting from whatever is on the screen lets a second click interrupt.
 */
export function stateAt(from, to, ms) {
  if (ms >= movementEnds(from, to)) return to;
  const loss = lossAt(ms);
  const growFrom = growthStarts(from, to);
  const dark = to.dark.map((end, n) => darkAt(from.dark[n], end, loss));
  const dimmed = growFrom === 0 ? from.light : between(from.light, to.lightAfterLoss, loss);

  if (to.filling && ms >= growFrom) {
    const growth = ease((ms - growFrom) / GROW);
    const start = growFrom === 0 ? from.run : [0, 0];
    // India brightens late, because the fuel has to get there first.
    return { ...to, dark, run: betweenAll(start, [0, 1], growth), light: between(dimmed, to.light, growth ** 2) };
  }
  const gone = loss === 1;
  return {
    dark,
    extra: gone ? to.extra.map(() => 0) : from.extra,
    run: gone ? [0, 0] : betweenAll(from.run, [1, 1], loss),
    filling: false,
    light: dimmed,
    lightAfterLoss: to.lightAfterLoss,
  };
}

/** Going off, the dark spreads from the country. Coming back, new light pushes it into India. */
function darkAt(from, end, part) {
  if (part === 1 || same(from, end)) return end;
  const comingBack = end[1] === 0;
  return betweenAll(from, comingBack ? [1, 1] : end, part);
}
