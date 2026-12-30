import { memo } from 'react';

const visible = (width) => Math.max(1, width); // under a pixel, a line would disappear

/** A finger can't point without pressing, so only a mouse or a pen counts. */
export const pointing = (onPoint) => ({
  onPointerEnter: (event) => { if (event.pointerType !== 'touch') onPoint(true); },
  onPointerLeave: () => onPoint(false),
});

/**
 * One country's line. It is drawn lying flat, from the country at 0 to India at `length`, and then turned into place,
 * so everything that moves along it only has to move sideways.
 */
export default function Line({ n, from, to, width, extra, state, near, onPoint, onClick }) {
  const length = Math.hypot(to.x - from.x, to.y - from.y);
  const turn = (Math.atan2(to.y - from.y, to.x - from.x) * 180) / Math.PI;
  const [darkFrom, darkTo] = state.dark[n].map((part) => part * length);
  const [runFrom, runTo] = state.run.map((part) => part * length);
  const now = visible(width);
  const classes = ['flow-line', onClick && 'flow-switch', near && 'flow-near'].filter(Boolean).join(' ');

  return (
    <g className={classes} transform={`translate(${from.x} ${from.y}) rotate(${turn})`} style={{ '--n': n }} {...pointing(onPoint)} onClick={onClick}>
      <Bar className="flow-touch" to={length} width={Math.max(24, width)} />
      {darkTo > darkFrom && <path className="flow-off" d={`M${darkFrom} 0H${darkTo}`} />}
      <clipPath id={`flow-lit-${n}`}>
        <Bar to={darkFrom} width={1000} />
        <Bar from={darkTo} to={length} width={1000} />
      </clipPath>
      <g clipPath={`url(#flow-lit-${n})`}>
        <g className="flow-arrives">
          {extra > 0 && <Bar className="flow-extra" from={runFrom} to={runTo} width={now + extra} />}
          <Bar className="flow-now" to={length} width={now} />
          <Pulses length={length} width={now} />
        </g>
      </g>
    </g>
  );
}

const APART = 150; // one pulse to the next, and how far they move before the movement repeats: see flow-travel in Flow.css

/** Light on its way to India: soft, bright at the front, spilling a little over the line's edges. */
const Pulses = memo(function Pulses({ length, width }) {
  const starts = Array.from({ length: Math.ceil(length / APART) + 1 }, (_, n) => (n - 1) * APART);
  return (
    <g className="flow-moving">
      {starts.map((x) => <ellipse key={x} cx={x + APART / 2} rx={APART * 0.46} ry={width / 2 + 4} fill="url(#flow-pulse)" />)}
    </g>
  );
});

const Bar = ({ from = 0, to, width, ...rest }) => <rect x={from} y={-width / 2} width={Math.max(0, to - from)} height={width} {...rest} />;
