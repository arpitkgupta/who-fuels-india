import { useMemo } from 'react';
import { arrange, daysOf, daysText, extraText, extraTonnes, linesFor } from './layout.js';
import { useMovement } from './useMovement.js';
import { useSize } from './useSize.js';
import './Flow.css';

/** The picture. It draws the answer it is given: the page works out `result` and remembers what is off. */
export default function Flow({ fuel, result, onToggle }) {
  // A new fuel is a new picture, so nothing moves from one fuel's lines to another's.
  return <Picture key={fuel.id} fuel={fuel} result={result} onToggle={onToggle} />;
}

function Picture({ fuel, result, onToggle }) {
  const [stage, size] = useSize();
  const picture = useMemo(() => linesFor(fuel), [fuel]);
  const { centre, hub, pixelsPerTonne, places } = useMemo(
    () => arrange(picture, size.width, size.height), [picture, size]);
  // These three figures decide the picture. An equal answer in a new object must not start the movement again.
  const { supplier = null, lost = 0, replacedTonnes = 0 } = result ?? {};
  const target = useMemo(() => endState(picture, result), [picture, supplier, lost, replacedTonnes]);
  const shown = useMovement(target);
  const glow = Math.min(size.width, size.height) * 0.33;

  return (
    <div className="flow" ref={stage} role="group" aria-label="Countries that sell India this fuel. Press one to switch it off.">
      <svg aria-hidden="true">
        <defs>
          <radialGradient id="flow-glow">
            <stop offset="0" stopColor="#ffd98a" />
            <stop offset=".3" stopColor="var(--light)" stopOpacity=".6" />
            <stop offset="1" stopColor="var(--light)" stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx={centre.x} cy={centre.y} r={glow * shown.light} opacity={shown.light ** 2} fill="url(#flow-glow)" />
        {picture.lines.map((line, n) => (
          <Line
            key={line.name}
            from={places[n].start}
            to={centre}
            width={line.tonnes * pixelsPerTonne}
            extra={shown.extra[n] * pixelsPerTonne}
            dark={shown.dark[n]}
            onClick={line.switchable ? () => onToggle(line.name) : undefined}
          />
        ))}
        <circle className="flow-hub" cx={centre.x} cy={centre.y} r={hub} />
        <text className="flow-india" x={centre.x} y={centre.y}>India</text>
      </svg>
      {picture.lines.map((line, n) => (
        <Label
          key={line.name}
          line={line}
          place={places[n].label}
          off={supplier === line.name}
          days={daysOf(line.tonnes, picture.total)}
          extraDays={daysOf(shown.extra[n], picture.total)}
          onToggle={onToggle}
        />
      ))}
    </div>
  );
}

/** Where the movement has to end for this answer. */
function endState({ total, lines }, result) {
  const lost = result?.lost ?? 0;
  const replaced = result?.replacedTonnes ?? 0;
  return {
    dark: lines.map((line) => (line.name === result?.supplier ? 1 : 0)),
    extra: lines.map((line) => (replaced > 0 ? extraTonnes(line, result) : 0)),
    light: 1 - (lost - replaced) / total,
    lightAfterLoss: 1 - lost / total,
  };
}

const visible = (width) => Math.max(1, width); // under a pixel, a line would disappear

function Line({ from, to, width, extra, dark, onClick }) {
  const d = `M${from.x} ${from.y}L${to.x} ${to.y}`;
  return (
    <g className={onClick && 'flow-switch'} onClick={onClick}>
      {onClick && <path className="flow-touch" d={d} strokeWidth={Math.max(24, width)} />}
      {dark > 0 && <path className="flow-off" d={d} opacity={dark} />}
      {dark < 1 && (
        <g opacity={1 - dark}>
          {extra > 0 && <path className="flow-extra" d={d} strokeWidth={visible(width) + extra} />}
          <path className="flow-now" d={d} strokeWidth={visible(width)} />
          <path className="flow-moving" d={d} strokeWidth={visible(width * 0.22)} />
        </g>
      )}
    </g>
  );
}

function Label({ line, place, off, days, extraDays, onToggle }) {
  const amount = extraDays > 0 ? extraText(extraDays) : daysText(days);
  const words = (
    <>
      <span className="flow-name">{place.text}</span>{' '}
      <span className="flow-days">{off ? 'off' : amount}</span>
    </>
  );
  const position = { left: place.x, top: place.y };
  if (!line.switchable) return <div className="flow-label" style={position}>{words}</div>;
  return (
    <button type="button" className="flow-label" style={position} aria-pressed={off} onClick={() => onToggle(line.name)}>
      {words}
    </button>
  );
}
