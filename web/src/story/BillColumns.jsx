import ChartTable from './ChartTable.jsx';
import { useWidth } from './chart.js';
import { billFigures, billion } from './figures.js';

const HEIGHT = 500;
const BASE = HEIGHT - 34;
const TOP = 64;

export default function BillColumns({ bill }) {
  const [ref, width] = useWidth();
  const { years, latest, dearest } = billFigures(bill);
  const step = width / years.length;
  const narrow = step < 62;
  const w = step * 0.72;
  const y = (total) => BASE - (total / dearest.total) * (BASE - TOP);
  const partYears = years.filter((v) => !v.full);

  return (
    <figure className="picture" ref={ref}>
      <svg width={width} height={HEIGHT} aria-hidden="true">
        {years.map((v, i) => {
          const middle = i * step + step / 2;
          const marked = v === latest || v === dearest;
          const kind = v === latest ? 'lit' : v === dearest ? 'full' : v.full ? 'empty' : 'dashed';
          return (
            <g key={v.year}>
              <rect className={kind} x={middle - w / 2} y={y(v.total)} width={w} height={BASE - y(v.total)} />
              {v.full && (
                <text className={marked ? 'name' : 'label'} x={middle} y={y(v.total) - 10} textAnchor="middle">{Math.round(v.total)}</text>
              )}
              {v === dearest && <text className="label" x={middle} y={y(v.total) - 34} textAnchor="middle">dearest year</text>}
              {!v.full && !narrow && (
                <text className="label" textAnchor="middle" y={y(v.total) - 28}>
                  <tspan x={middle}>{Math.round(v.total)} in</tspan><tspan x={middle} dy="18">{v.months} months</tspan>
                </text>
              )}
              {!v.full && narrow && (
                <text className="label" transform={`translate(${middle + 5} ${y(v.total) - 8}) rotate(-90)`}>
                  {Math.round(v.total)} in {v.months} months
                </text>
              )}
              {(step > 58 || marked) && (
                <text className={marked ? 'label strong' : 'label'} x={middle} y={HEIGHT - 10} textAnchor="middle">{narrow && !marked ? v.year.slice(2) : v.year}</text>
              )}
            </g>
          );
        })}
        <line className="axis" x1="0" x2={width} y1={BASE} y2={BASE} />
      </svg>
      <ChartTable caption="What India paid for imported crude oil, LNG and coal, in billions of US dollars"
        columns={['Year', 'Crude oil', 'LNG', 'Coal', 'Together']}
        rows={years.map((v) => [v.full ? v.year : `${v.year}, only ${v.months} months`, billion(v.crudeOil), billion(v.lng), billion(v.coal), billion(v.total)])} />
      <figcaption>
        {bill.unit}. Source: {bill.source}, {years[0].year} to {years.at(-1).year}. Years run from April to March. Dashed columns
        are part years, not to be set against full ones: {partYears.map((v) => `${v.year} has ${v.months} months`).join(', ')}.{' '}
        {years.at(-1).year} can still be revised.
      </figcaption>
    </figure>
  );
}
