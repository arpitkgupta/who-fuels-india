import { memo, useMemo } from 'react';
import { arrange, daysOf, daysText, extraText, extraTonnes, linesFor } from './layout.js';
import Line, { pointing } from './Line.jsx';
import { useMovement } from './useMovement.js';
import { useSize } from './useSize.js';
import './Flow.css';

/**
 * The picture. It draws the answer it is given: the page works out `result`, and remembers what is off and what is pointed at
 * (`near`), so that the words can answer too.
 */
export default function Flow({ fuel, ...rest }) {
  // A new fuel is a new picture, so nothing moves from one fuel's lines to another's.
  return <Picture key={fuel.id} fuel={fuel} {...rest} />;
}

function Picture({ fuel, result, near = null, onPoint, onToggle }) {
  const [stage, size] = useSize();
  const picture = useMemo(() => linesFor(fuel), [fuel]);
  const { centre, hub, pixelsPerTonne, places, scale } = useMemo(
    () => arrange(picture, size.width, size.height), [picture, size]);
  // These three figures decide the picture. An equal answer in a new object must not start the movement again.
  const { supplier = null, lost = 0, replacedTonnes = 0 } = result ?? {};
  const target = useMemo(() => endState(picture, result), [picture, supplier, lost, replacedTonnes]);
  const shown = useMovement(target);
  const glow = Math.min(size.width, size.height) * 0.33;

  return (
    <div className="flow" ref={stage} style={{ '--scale': scale }} role="group" aria-label="Countries that sell India this fuel. Press one to switch it off.">
      <svg aria-hidden="true" className={near && !result ? 'flow-pointing' : undefined}>
        <defs>
          <radialGradient id="flow-glow">
            <stop offset="0" stopColor="#ffd98a" />
            <stop offset=".3" stopColor="var(--light)" stopOpacity=".6" />
            <stop offset="1" stopColor="var(--light)" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="flow-pulse" fx=".8">
            <stop offset="0" stopColor="#fffaf0" stopOpacity=".95" />
            <stop offset=".35" stopColor="var(--glow)" stopOpacity=".5" />
            <stop offset="1" stopColor="var(--light)" stopOpacity="0" />
          </radialGradient>
        </defs>
        <g className="flow-glow">
          <circle cx={centre.x} cy={centre.y} r={glow * shown.light} opacity={shown.light ** 2} fill="url(#flow-glow)" />
        </g>
        {picture.lines.map((line, n) => (
          <Line
            key={line.name}
            n={n}
            from={places[n].start}
            to={centre}
            width={line.tonnes * pixelsPerTonne}
            extra={shown.extra[n] * pixelsPerTonne}
            state={shown}
            near={near === line.name}
            onPoint={(pointed) => onPoint?.(pointed ? line.name : null)}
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
          extraDays={shown.filling ? daysOf(shown.extra[n], picture.total) : 0}
          near={near === line.name}
          onPoint={onPoint}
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
    dark: lines.map((line) => [0, line.name === result?.supplier ? 1 : 0]),
    extra: lines.map((line) => (replaced > 0 ? extraTonnes(line, result) : 0)),
    run: [0, replaced > 0 ? 1 : 0],
    filling: replaced > 0,
    light: 1 - (lost - replaced) / total,
    lightAfterLoss: 1 - lost / total,
  };
}

// A name doesn't change while its line moves, so it isn't drawn again for every frame.
const Label = memo(function Label({ line, place, off, days, extraDays, near, onPoint, onToggle }) {
  const words = (
    <>
      <span className="flow-name">{place.text}</span>{' '}
      {extraDays > 0
        ? <span className="flow-days flow-more">{extraText(extraDays)}</span>
        : <span className="flow-days">{off ? 'off' : daysText(days)}</span>}
    </>
  );
  const shared = {
    className: near ? 'flow-label flow-near' : 'flow-label',
    style: { left: place.x, top: place.y },
    ...pointing((pointed) => onPoint?.(pointed ? line.name : null)),
  };
  if (!line.switchable) return <div {...shared}>{words}</div>;
  return (
    <button type="button" {...shared} onFocus={() => onPoint?.(line.name)} onBlur={() => onPoint?.(null)} aria-pressed={off} onClick={() => onToggle(line.name)}>
      {words}
    </button>
  );
});
