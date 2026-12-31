import Fold from '../Fold.jsx';
import ChartTable from './ChartTable.jsx';
import Pen from './Pen.jsx';
import { chartHeight, linePath, spread, useChartSize } from './chart.js';
import { usePen, useReached, valueAt } from './drawing.js';
import { crudeFigures, percent } from './figures.js';

const TOP = 40;
const DRAWN = ['Russia', 'Iraq', 'Saudi Arabia'];
const STYLE = { Russia: 'line-light', Iraq: 'line-quiet', 'Saudi Arabia': 'line-dark' };

export default function CrudeLines({ crudeShares }) {
  const [ref, width, windowHeight] = useChartSize();
  const { before, after, peak, now } = crudeFigures(crudeShares);
  // Along the flat years, a stop where the rise begins, then up past Iraq.
  const pen = usePen(useReached(ref), [{ to: before.index, takes: 1000, hold: 350 }, { to: now.index, takes: 1600 }]);
  const lines = DRAWN.map((name) => crudeShares.countries.find((c) => c.country === name));
  const wide = width > 700;
  const height = chartHeight(width, windowHeight, 0.61, 780);
  const base = height - 36;
  const highest = Math.max(...lines.flatMap((c) => c.shares));
  const left = 8;
  const right = width - (wide ? 200 : 134);
  const x = (i) => left + (i / now.index) * (right - left);
  const y = (share) => base - (share / highest) * (base - TOP);
  const names = spread(lines.map((c) => y(now[c.country])), 26);
  const marks = [before, after, ...(peak.index === now.index ? [] : [peak])];
  const passed = (i) => (pen >= i ? 'comes' : 'comes not-yet');

  return (
    <figure className="picture" ref={ref}>
      <svg width={width} height={height} aria-hidden="true">
        <line className="axis" x1="0" x2={right} y1={base} y2={base} />
        {crudeShares.years.map((year, i) => (wide || [before.index, now.index].includes(i)) && (
          <text key={year} className="label" x={x(i)} y={base + 28} textAnchor={i === 0 ? 'start' : 'middle'}>{year}</text>
        ))}
        <Pen start={x(0)} x={x(pen)} y={y(valueAt(lines[0].shares, pen))} height={height} done={pen === now.index}>
          {[...lines].reverse().map((c) => (
            <path key={c.country} className={STYLE[c.country]} d={linePath(c.shares.map((s, i) => [x(i), y(s)]))} />
          ))}
        </Pen>
        {marks.map((m) => (
          <g key={m.year} className={passed(m.index)}>
            <circle className="lit" cx={x(m.index)} cy={y(m.Russia)} r="7" />
            <text className="name lit" x={x(m.index) + (m === after ? 16 : -14)} y={y(m.Russia) + (m === after ? 28 : -14)}
              textAnchor={m === after ? 'start' : 'end'}>{percent(m.Russia)}</text>
          </g>
        ))}
        <g className={passed(now.index)}>
          <circle className="lit" cx={x(now.index)} cy={y(now.Russia)} r="7" />
          {lines.map((c, i) => (
            <text key={c.country} className={c.country === 'Russia' ? 'name lit' : 'label'} x={right + 16} y={names[i] + 6}>
              {c.country} {percent(now[c.country])}
            </text>
          ))}
        </g>
      </svg>
      <ChartTable caption="Who sells India its crude oil: share of imports by weight"
        columns={['Year', ...crudeShares.countries.map((c) => (c.country === 'Other' ? 'All other countries' : c.country))]}
        rows={crudeShares.years.map((year, i) => [year, ...crudeShares.countries.map((c) => percent(c.shares[i]))])} />
      <figcaption>
        <Fold label="About these figures">
          {crudeShares.unit}. Source: {crudeShares.source}, {crudeShares.years[0]} to {now.year}, complete years from April to March.
          Not drawn: all other countries together, {percent(before.Other)} in {before.year} and {percent(now.Other)} in {now.year}.
        </Fold>
      </figcaption>
    </figure>
  );
}
