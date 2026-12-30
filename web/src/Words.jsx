import { useLayoutEffect, useRef, useState } from 'react';
import { LOSS, STILL, lossAt, wantsNoMovement } from './flow/movement.js';

const FUEL = { crude_oil: 'oil', lng: 'liquefied gas', coking_coal: 'coking coal', other_coal: 'other coal' };

/** Lets each sentence wait for its moment in the picture. The text itself is in the page from the start. */
const after = (ms) => ({ '--after': `${ms}ms` });
const GAP_SAID = LOSS + STILL;

/**
 * The words beside the picture. `lost` holds the sentences for the country that is off, or null.
 * `plays` is false when the page opens on a switched-off country: then everything is simply there.
 */
export default function Words({ fuel, off, lost, days, plays }) {
  const key = `${fuel.id} ${off}`; // a new country is a new story; only changing who fills the gap is not
  const arrives = plays ? 'what-if-later' : undefined;
  return (
    <div aria-live="polite">
      <h1>
        {lost ? (
          <span key={key} className="what-if-lost">
            {lost.before}<Days text={lost.days} days={days} counts={plays} /><span className={arrives} style={after(LOSS)}>{lost.after}</span>
          </span>
        ) : 'Who fuels India?'}
      </h1>
      {lost ? (
        <div key={key}>
          <p className={arrives} style={after(GAP_SAID)}>{lost.gap}</p>
          <div className={arrives} style={after(GAP_SAID + 400)}>
            {lost.record && <p className="what-if-more">{lost.record}</p>}
            <p className="what-if-more">{lost.bill}</p>
          </div>
        </div>
      ) : (
        <>
          <p className="what-if-invite">Click a country to switch it off.</p>
          <p>Every line of light is a country selling India <strong>{FUEL[fuel.id]}</strong>. The wider the line, the more it sells.</p>
        </>
      )}
    </div>
  );
}

/**
 * The number climbs while the line runs dry. The exact text is there all along, for screen readers and for anyone who doesn't
 * see the movement; the climbing figure is only painted over it, by what-if.css, and goes away at the end.
 */
function Days({ text, days, counts }) {
  const element = useRef(null);

  useLayoutEffect(() => {
    if (!counts || Math.round(days) < 2 || wantsNoMovement()) return undefined;
    const { dataset } = element.current;
    const began = performance.now();
    let frame;
    const step = () => {
      const ms = performance.now() - began;
      if (ms >= LOSS) { delete dataset.counting; return; }
      const soFar = Math.round(days * lossAt(ms));
      dataset.counting = `${soFar} ${soFar === 1 ? 'day' : 'days'}`;
      frame = requestAnimationFrame(step);
    };
    step();
    return () => { cancelAnimationFrame(frame); delete dataset.counting; };
  }, [days, counts]);

  return <em ref={element}>{text}</em>;
}

export function WhoFills({ filled, onChange, plays }) {
  const [arrivesLate] = useState(plays); // only the first time: after that the buttons stay
  return (
    <div className={`what-if-choice ${arrivesLate ? 'what-if-later' : ''}`} style={after(GAP_SAID + 700)} role="group" aria-label="Who fills the gap">
      <button type="button" aria-pressed={filled} onClick={() => onChange(true)}>Others fill the gap</button>
      <button type="button" aria-pressed={!filled} onClick={() => onChange(false)}>Nobody does</button>
    </div>
  );
}
