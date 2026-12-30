// The two-part movement after a click: first the loss, a pause to feel it, then the others growing.

const LOSS = 700;
const GROW_FROM = 1100;
const GROW = 1200;
export const MOVEMENT_ENDS = GROW_FROM + GROW;

const ease = (part) => 1 - (1 - Math.min(1, Math.max(0, part))) ** 3;
const between = (from, to, part) => from + (to - from) * part;

/**
 * What to draw `ms` after a click. A state is { dark, extra, light, lightAfterLoss }: for each line, how dark it is (0 to 1)
 * and its extra tonnes, then how bright India is. Starting from whatever is on the screen lets a second click interrupt.
 */
export function stateAt(from, to, ms) {
  if (ms >= MOVEMENT_ENDS) return to;
  const loss = ease(ms / LOSS);
  const growth = ease((ms - GROW_FROM) / GROW);
  return {
    dark: to.dark.map((dark, n) => between(from.dark[n], dark, loss)),
    extra: to.extra.map((extra, n) => from.extra[n] * (1 - loss) + extra * growth),
    light: between(between(from.light, to.lightAfterLoss, loss), to.light, growth),
    lightAfterLoss: to.lightAfterLoss,
  };
}
