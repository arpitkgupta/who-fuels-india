import Fold from '../Fold.jsx';
import ChartTable from './ChartTable.jsx';
import { chartHeight, useChartSize } from './chart.js';
import { useReached } from './drawing.js';
import { billFigures, billion } from './figures.js';

const TOP = 64;

export default function BillColumns({ bill }) {
  const [ref, width, windowHeight] = useChartSize();
  const stage = useReached(ref);
  const { years, latest, dearest } = billFigures(bill);
  const height = chartHeight(width, windowHeight, 0.64, 720);
  const base = height - 34;
  const step = width / years.length;
  const narrow = step < 62;
  const w = step * 0.72;
  const y = (total) => base - (total / dearest.total) * (base - TOP);
  const partYears = years.filter((v) => !v.full);

  return (
    <figure className={`picture ${stage}`} ref={ref}>
      <svg width={width} height={height} aria-hidden="true">
        {years.map((v, i) => {
          const middle = i * step + step / 2;
          const marked = v === latest || v === dearest;
          // A part year only fades in: rising beside the full ones would compare them.
          const kind = v === latest ? 'lit' : v === dearest ? 'full' : v.full ? 'empty' : 'dashed';
          return (
            <g key={v.year} style={{ '--n': v === latest ? i + 4 : i }}>
              <rect className={`${kind} ${v.full ? 'rises' : 'lands'}`} x={middle - w / 2} y={y(v.total)} width={w} height={base - y(v.total)} />
              {v.full && (
                <text className={marked ? 'name lands' : 'label lands'} x={middle} y={y(v.total) - 10} textAnchor="middle">{Math.round(v.total)}</text>
              )}
              {v === dearest && <text className="label lands" x={middle} y={y(v.total) - 34} textAnchor="middle">dearest year</text>}
              {!v.full && !narrow && (
                <text className="label lands" textAnchor="middle" y={y(v.total) - 28}>
                  <tspan x={middle}>{Math.round(v.total)} in</tspan><tspan x={middle} dy="18">{v.months} months</tspan>
                </text>
              )}
              {!v.full && narrow && (
                <text className="label lands" transform={`translate(${middle + 5} ${y(v.total) - 8}) rotate(-90)`}>
                  {Math.round(v.total)} in {v.months} months
                </text>
              )}
              {(step > 58 || marked) && (
                <text className={marked ? 'label strong' : 'label'} x={middle} y={height - 8} textAnchor="middle">{narrow && !marked ? v.year.slice(2) : v.year}</text>
              )}
            </g>
          );
        })}
        <line className="axis" x1="0" x2={width} y1={base} y2={base} />
      </svg>
      <ChartTable caption="What India paid for imported crude oil, LNG and coal, in billions of US dollars"
        columns={['Year', 'Crude oil', 'LNG', 'Coal', 'Together']}
        rows={years.map((v) => [v.full ? v.year : `${v.year}, only ${v.months} months`, billion(v.crudeOil), billion(v.lng), billion(v.coal), billion(v.total)])} />
      <figcaption>
        <Fold label="About these figures">
          {bill.unit}. Source: {bill.source}, {years[0].year} to {years.at(-1).year}. Years run from April to March. Dashed columns
          are part years, not to be set against full ones: {partYears.map((v) => `${v.year} has ${v.months} months`).join(', ')}.{' '}
          {years.at(-1).year} can still be revised.
          {bill.doubtful.map(({ year, country, usdMillion }) => (
            ` ${year} includes a record of US$\u00a0${(usdMillion / 1000).toFixed(1)}\u00a0billion from ${country} whose value looks far too high for its weight.`))}
        </Fold>
      </figcaption>
    </figure>
  );
}
