import Fold from '../Fold.jsx';
import ChartTable from './ChartTable.jsx';
import Pen from './Pen.jsx';
import { chartHeight, linePath, spread, useChartSize } from './chart.js';
import { usePen, useReached, valueAt } from './drawing.js';
import { lngFigures, monthName, percent } from './figures.js';

const TOP = 48;
const STYLE = { Qatar: 'line-light', 'United States': 'line-quiet', Oman: 'line-dark' };

export default function LngLines({ lngShares, more }) {
  const [ref, width, windowHeight] = useChartSize();
  const { now, before, yearly } = lngFigures(lngShares);
  // Up to a year ago, a stop there, then Qatar falls while the other two rise.
  const pen = usePen(useReached(ref), [{ to: before.index, takes: 1400, hold: 450 }, { to: now.index, takes: 1300 }]);
  const { months, countries } = lngShares;
  const qatar = countries.find((c) => c.country === 'Qatar');
  const highest = Math.max(...countries.flatMap((c) => c.shares));
  const height = chartHeight(width, windowHeight, 0.68, 780);
  const base = height - 34;
  const right = width - 176;
  const x = (i) => (i / now.index) * right;
  const y = (share) => base - (share / highest) * (base - TOP);
  const names = spread(countries.map((c) => y(now[c.country])), 26);
  const januaries = months.map((month, i) => ({ month, i })).filter(({ month }) => month.endsWith('-01'));
  const passed = (i) => (pen >= i ? 'comes' : 'comes not-yet');
  const every = right / januaries.length < 44 ? 3 : 1;

  return (
    <figure className="picture" ref={ref}>
      <svg width={width} height={height} aria-hidden="true">
        <line className="axis" x1="0" x2={right} y1={base} y2={base} />
        {januaries.map(({ month, i }, n) => (
          <g key={month}>
            <line className="axis" x1={x(i)} x2={x(i)} y1={base} y2={base + 6} />
            {n % every === 0 && <text className="label" x={x(i)} y={base + 26} textAnchor="middle">{month.slice(0, 4)}</text>}
          </g>
        ))}
        <Pen start={x(0)} x={x(pen)} y={y(valueAt(qatar.shares, pen))} height={height} done={pen === now.index}>
          {[...countries].reverse().map((c) => (
            <path key={c.country} className={STYLE[c.country]} d={linePath(c.shares.map((s, i) => [x(i), y(s)]))} />
          ))}
        </Pen>
        <g className={passed(before.index)}>
          <line className="drop" x1={x(before.index)} x2={x(before.index)} y1={y(before.Qatar)} y2={base} />
          <circle className="lit" cx={x(before.index)} cy={y(before.Qatar)} r="7" />
          <text className="name lit" x={x(before.index)} y={y(before.Qatar) - 36} textAnchor="middle">{percent(before.Qatar)}</text>
          {width > 500 && (
            <text className="label" x={x(before.index)} y={y(before.Qatar) - 16} textAnchor="middle">{monthName(before.month)}</text>
          )}
        </g>
        <g className={passed(now.index)}>
          <circle className="lit" cx={x(now.index)} cy={y(now.Qatar)} r="7" />
          {countries.map((c, i) => (
            <text key={c.country} className={c.country === 'Qatar' ? 'name lit' : 'label'} x={right + 16} y={names[i] + 6}>
              {c.country} {percent(now[c.country])}
            </text>
          ))}
        </g>
      </svg>
      <ChartTable caption="Who sells India its LNG: share of imports by weight, over twelve months"
        columns={['Twelve months to', ...countries.map((c) => c.country)]}
        rows={yearly.map((p) => [monthName(p.month), ...countries.map((c) => percent(p[c.country]))])} />
      <figcaption>
        <Fold label="More about this fall">
          {more}
          <p>
            {lngShares.unit}. Source: {lngShares.source}, {monthName(months[0])} to {monthName(now.month)}. The newest months
            can still be revised. Other sellers aren’t drawn, so these don’t add up to 100%.
          </p>
        </Fold>
      </figcaption>
    </figure>
  );
}
