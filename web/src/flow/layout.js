// Where each line goes and how wide it is. Plain arithmetic, so it can be tested without a browser.

const OWN_LINE = 9;
const FULL_YEAR = 365;

const add = (values) => values.reduce((sum, value) => sum + (value ?? 0), 0);

/** The nine largest sellers get a line each; everyone else shares the last one. */
export function linesFor(fuel) {
  const sellers = fuel.suppliers.map((supplier) => ({ name: supplier.country, tonnes: supplier.tonnes }));
  const unnamed = fuel.unspecified?.tonnes ?? 0;
  const total = add(sellers.map((seller) => seller.tonnes)) + unnamed;
  const lines = sellers.slice(0, OWN_LINE).map((seller) => ({ ...seller, countries: [seller.name], switchable: true }));
  const small = sellers.slice(OWN_LINE);
  if (small.length || unnamed) {
    lines.push({
      name: groupName(small.length, unnamed),
      tonnes: add(small.map((seller) => seller.tonnes)) + unnamed,
      countries: small.map((seller) => seller.name),
      switchable: false,
    });
  }
  return { total, lines };
}

function groupName(count, unnamed) {
  if (!count) return 'Country not named';
  const sellers = `${count} smaller ${count === 1 ? 'seller' : 'sellers'}`;
  return unnamed ? `${sellers} + country not named` : sellers;
}

/** Extra tonnes this line has to carry. Fuel without a named country never fills a gap, so it adds nothing. */
export function extraTonnes(line, result) {
  return result ? add(line.countries.map((country) => result.extra[country])) : 0;
}

export const daysOf = (tonnes, total) => (tonnes / total) * FULL_YEAR;

export function daysText(days) {
  if (days < 0.5) return 'under 1 day';
  const whole = Math.round(days);
  return `${whole} ${whole === 1 ? 'day' : 'days'}`;
}

export const extraText = (days) => (days < 0.5 ? '+ under 1 day' : `+${daysText(days)}`);

/** Breaks a name into rows, because the picture needs to know how big each label is. */
export function wrap(name, longest) {
  const rows = [''];
  for (const word of name.split(' ')) {
    const row = `${rows.at(-1)} ${word}`.trim();
    if (row.length <= longest || !rows.at(-1)) rows[rows.length - 1] = row;
    else rows.push(word);
  }
  return rows;
}

const LETTER = 8.8; // pixels, a little over the average for the label's type
const ROW = 18;
const NARROWEST_LABEL = 78; // room for "under 1 day"
const GAP = 9; // between a label and its line
const EDGE = 7; // corner labels lean out this far past the straight ones

function labelFor(line, longest, scale) {
  const rows = wrap(line.name, longest);
  return {
    text: rows.join('\n'),
    width: Math.max(NARROWEST_LABEL, ...rows.map((row) => row.length * LETTER)) * scale,
    height: (rows.length + 1) * ROW * scale,
  };
}

/**
 * Places the lines around India, largest at the upper left, then clockwise.
 * Nothing here depends on what is switched off, so lines never move or change scale after a click.
 */
export function arrange({ total, lines }, width, height) {
  const narrow = width < 600;
  // On a big screen everything grows together, or the lines would look thin in all that space.
  const scale = narrow ? 1 : Math.min(1.5, Math.max(1, Math.min(width, height) / 700));
  const gap = GAP * scale;
  const hub = narrow ? 36 : 59 * scale;
  const centre = { x: width / 2, y: height / 2 };
  const pixelsPerTonne = (narrow ? 80 : 135 * scale) / total;
  const labels = lines.map((line) => labelFor(line, narrow ? 10 : 13, scale));
  const reachX = width / 2 - EDGE - gap - Math.max(...labels.map((label) => label.width));
  const reachY = height / 2 - EDGE - gap - Math.max(...labels.map((label) => label.height));

  const places = directions(lines, total).map((angle, n) => {
    const label = labels[n];
    const x = Math.cos(angle);
    const y = Math.sin(angle);
    const start = 1 / Math.hypot(x / reachX, y / reachY); // where this direction meets the ellipse
    // How far the label reaches back towards India. Past this no corner of the line can touch it, however wide it gets.
    const back = (Math.abs(x) * label.width + Math.abs(y) * label.height) / 2;
    return {
      start: { x: centre.x + x * start, y: centre.y + y * start },
      label: { ...label, x: centre.x + x * (start + gap + back), y: centre.y + y * (start + gap + back) },
    };
  });
  return { centre, hub, pixelsPerTonne, places, scale };
}

/** Wide lines get more of the circle, so that neighbours don't run into each other before they reach India. */
function directions(lines, total) {
  const evenPart = (Math.PI * 1.4) / lines.length;
  const widest = lines.map((line) => widestTonnes(line, lines, total));
  const slices = widest.map((tonnes) => evenPart + (Math.PI * 0.6) * (tonnes / add(widest)));
  let angle = -Math.PI * 0.8 - slices[0] / 2;
  return slices.map((slice) => {
    angle += slice;
    return angle - slice / 2;
  });
}

/** A line is at its widest when the largest other seller is off. */
function widestTonnes(line, lines, total) {
  const largestOther = Math.max(0, ...lines.filter((other) => other !== line && other.switchable).map((other) => other.tonnes));
  return line.tonnes / (1 - largestOther / total);
}
