import ChartTable from './ChartTable.jsx';
import { linePath, spread, useWidth } from './chart.js';
import { crudeFigures, percent } from './figures.js';

const BASE = 570;
const DRAWN = ['Russia', 'Iraq', 'Saudi Arabia'];
const STYLE = { Russia: 'line-light', Iraq: 'line-quiet', 'Saudi Arabia': 'line-dark' };

export default function CrudeLines({ crudeShares }) {
  const [ref, width] = useWidth();
  const { before, after, peak, now } = crudeFigures(crudeShares);
  const lines = DRAWN.map((name) => crudeShares.countries.find((c) => c.country === name));
  const wide = width > 700;
  // On a wide screen the words sit in the empty space above the old suppliers' lines, so the chart starts lower.
  const top = wide ? 100 : 40;
  const highest = Math.max(...lines.flatMap((c) => c.shares));
  const left = 8;
  const right = width - (wide ? 190 : 134);
  const x = (i) => left + (i / now.index) * (right - left);
  const y = (share) => BASE - (share / highest) * (BASE - top);
  const names = spread(lines.map((c) => y(now[c.country])), 24);
  const marks = [before, after, ...(peak.index === now.index ? [] : [peak])];

  return (
    <figure className="picture" ref={ref}>
      <svg width={width} height={BASE + 36} aria-hidden="true">
        <line className="axis" x1="0" x2={right} y1={BASE} y2={BASE} />
        {crudeShares.years.map((year, i) => (wide || [before.index, now.index].includes(i)) && (
          <text key={year} className="label" x={x(i)} y={BASE + 26} textAnchor={i === 0 ? 'start' : 'middle'}>{year}</text>
        ))}
        {[...lines].reverse().map((c) => (
          <path key={c.country} className={STYLE[c.country]} d={linePath(c.shares.map((s, i) => [x(i), y(s)]))} />
        ))}
        {marks.map((m) => (
          <g key={m.year}>
            <circle className="lit" cx={x(m.index)} cy={y(m.Russia)} r="7" />
            <text className="name lit" x={x(m.index) + (m === after ? 16 : -14)} y={y(m.Russia) + (m === after ? 26 : -12)}
              textAnchor={m === after ? 'start' : 'end'}>{percent(m.Russia)}</text>
          </g>
        ))}
        {lines.map((c, i) => (
          <text key={c.country} className={c.country === 'Russia' ? 'name lit' : 'label'} x={right + 14} y={names[i] + 6}>
            {c.country} {percent(now[c.country])}
          </text>
        ))}
      </svg>
      <ChartTable caption="Who sells India its crude oil: share of imports by weight"
        columns={['Year', ...crudeShares.countries.map((c) => (c.country === 'Other' ? 'All other countries' : c.country))]}
        rows={crudeShares.years.map((year, i) => [year, ...crudeShares.countries.map((c) => percent(c.shares[i]))])} />
      <figcaption>
        {crudeShares.unit}. Source: {crudeShares.source}, {crudeShares.years[0]} to {now.year}, complete years from April to March.
        Not drawn: all other countries together, {percent(before.Other)} in {before.year} and {percent(now.Other)} in {now.year}.
      </figcaption>
    </figure>
  );
}
