import { useMemo } from 'react';
import { arrange, daysOf, daysText, linesFor } from './layout.js';
import { useSize } from './useSize.js';
import './Flow.css';

export default function Flow({ fuel }) {
  const [stage, size] = useSize();
  const picture = useMemo(() => linesFor(fuel), [fuel]);
  const { centre, hub, pixelsPerTonne, places } = useMemo(
    () => arrange(picture, size.width, size.height), [picture, size]);

  return (
    <div className="flow" ref={stage}>
      <svg aria-hidden="true">
        <defs>
          <radialGradient id="flow-glow">
            <stop offset="0" stopColor="#ffd98a" />
            <stop offset=".3" stopColor="var(--light)" stopOpacity=".6" />
            <stop offset="1" stopColor="var(--light)" stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx={centre.x} cy={centre.y} r={Math.min(size.width, size.height) * 0.33} fill="url(#flow-glow)" />
        {picture.lines.map((line, n) => (
          <Line key={line.name} from={places[n].start} to={centre} width={line.tonnes * pixelsPerTonne} />
        ))}
        <circle className="flow-hub" cx={centre.x} cy={centre.y} r={hub} />
        <text className="flow-india" x={centre.x} y={centre.y}>India</text>
      </svg>
      {picture.lines.map((line, n) => (
        <div key={line.name} className="flow-label" style={{ left: places[n].label.x, top: places[n].label.y }}>
          <span className="flow-name">{places[n].label.text}</span>
          <span className="flow-days">{daysText(daysOf(line.tonnes, picture.total))}</span>
        </div>
      ))}
    </div>
  );
}

const visible = (width) => Math.max(1, width); // under a pixel, a line would disappear

function Line({ from, to, width }) {
  const d = `M${from.x} ${from.y}L${to.x} ${to.y}`;
  return (
    <g>
      <path className="flow-now" d={d} strokeWidth={visible(width)} />
      <path className="flow-moving" d={d} strokeWidth={visible(width * 0.22)} />
    </g>
  );
}
