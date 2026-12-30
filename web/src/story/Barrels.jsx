import { useId } from 'react';
import ChartTable from './ChartTable.jsx';
import { useWidth } from './chart.js';
import { change, dependencyFigures, percent } from './figures.js';

const TEN = Array.from({ length: 10 }, (_, i) => i);
/** How much of the i-th of ten is filled at this share: at 89.8% the ninth is 98% full. */
const filled = (share, i) => Math.min(1, Math.max(0, share / 10 - i));

export default function Barrels({ dependency }) {
  const [ref, width] = useWidth();
  const clip = useId();
  const { first, now, provisional } = dependencyFigures(dependency);
  const w = width / 13.15; // ten barrels and nine gaps of 0.35 barrel
  const step = w * 1.35;
  const h = w * 1.35;
  const x = (i) => i * step;
  const imported = Math.round(now.crudeOil);
  const others = [['Natural gas', 'naturalGas'], ['Coal', 'coal']];
  const below = h + 58;

  return (
    <figure className="picture" ref={ref}>
      <svg width={width} height={below + 112} aria-hidden="true">
        <clipPath id={clip}>
          {TEN.map((i) => <rect key={i} x={x(i)} y="2" width={w} height={h} rx={w * 0.12} />)}
        </clipPath>
        <g clipPath={`url(#${clip})`}>
          {TEN.map((i) => {
            const height = h * filled(now.crudeOil, i);
            return <rect key={i} className="lit" x={x(i)} y={2 + h - height} width={w} height={height} />;
          })}
        </g>
        {TEN.map((i) => (
          <g key={i}>
            <rect className="barrel" x={x(i)} y="2" width={w} height={h} rx={w * 0.12} />
            {[1, 2].map((n) => (
              <line key={n} className={filled(now.crudeOil, i) > 0.7 ? 'hoop-lit' : 'hoop'}
                x1={x(i)} x2={x(i) + w} y1={2 + (h * n) / 3} y2={2 + (h * n) / 3} />
            ))}
          </g>
        ))}
        <text className="name lit" x={x(0)} y={h + 28}>{imported}% imported</text>
        <text className="name" x={width} y={h + 28} textAnchor="end">
          {100 - imported}% {width > 600 ? 'from India’s own wells' : 'India’s own'}
        </text>
        {others.map(([name, key], row) => (
          <g key={key} transform={`translate(0 ${below + row * 58})`}>
            <text className="label" x={x(0)} y="16">
              <tspan className="strong">{name}: {percent(now[key])}</tspan>, {change(first[key], now[key])} {percent(first[key])} in {first.year}
            </text>
            {TEN.map((i) => (
              <g key={i}>
                <rect className="empty" x={x(i)} y="26" width={w} height="10" />
                <rect className="full" x={x(i)} y="26" width={w * filled(now[key], i)} height="10" />
              </g>
            ))}
          </g>
        ))}
      </svg>
      <ChartTable caption="Part of India's supply that is imported"
        columns={['Year', 'Crude oil', 'Natural gas', 'Coal']}
        rows={dependency.years.map((y) => [
          y.provisional ? `${y.year}, provisional` : y.year, percent(y.crudeOil), percent(y.naturalGas), percent(y.coal)])} />
      <figcaption>
        Source: {dependency.source}, {first.year} to {now.year}. Years run from April to March.
        {provisional.length > 0 && ` Provisional: ${provisional.join(' and ')}.`} Coal is counted by weight. Indian coal holds less
        energy, so by energy the imported part would be larger.
      </figcaption>
    </figure>
  );
}
