import { useEffect, useState } from 'react';
import { writeAddress } from './address.js';
import Flow from './flow/Flow.jsx';
import FuelSwitch from './flow/FuelSwitch.jsx';
import { linesFor } from './flow/layout.js';
import { cut } from './scenario/cut.js';
import { inWords } from './scenario/words.js';
import Words, { Pointed, WhoFills } from './Words.jsx';
import './what-if.css';

const monthName = (month) => new Date(`${month}-01T00:00:00Z`).toLocaleDateString('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });

/** Singapore is named only where the reader can see it: on a line of its own. */
function tradingHubs(fuel) {
  const shown = linesFor(fuel).lines.some((line) => line.name === 'Singapore');
  return shown ? 'Some, like Singapore, are trading hubs, so the fuel may come from elsewhere.' : 'Some may be trading hubs, so the fuel may come from elsewhere.';
}

/** The first screen: switch off a seller, see the picture and the words change together. */
export default function WhatIf({ data, view, onView, plays, heading }) {
  const [near, setNear] = useState(null); // the country pointed at, by mouse or by keyboard
  const [filled, setFilled] = useState(true);
  const fuel = data.fuels.find((f) => f.id === view.fuelId);
  const result = view.off ? cut(fuel, view.off, { replaced: filled ? 100 : 0 }) : null;

  // The click is the answer now, so the pointing ends until the visitor points again.
  const choose = (next) => { setNear(null); onView(next); };

  useEffect(() => {
    window.history.replaceState(null, '', window.location.pathname + writeAddress(view, data.fuels) + window.location.hash);
  }, [view, data]);

  return (
    <section className="what-if">
      <div className="what-if-words">
        <FuelSwitch fuels={data.fuels} current={fuel.id} onChange={(fuelId) => choose({ fuelId, off: null })} />
        <Words fuel={fuel} off={view.off} lost={result && inWords(fuel, result)} days={result?.days} plays={plays} heading={heading} />
        {!result && <Pointed fuel={fuel} name={near} />}
        {result && <WhoFills filled={filled} onChange={setFilled} plays={plays} />}
      </div>
      <div className="what-if-picture">
        <Flow
          fuel={fuel}
          result={result}
          near={near}
          onPoint={setNear}
          onToggle={(country) => choose({ ...view, off: view.off === country ? null : country })}
        />
      </div>
      <a className="what-if-next" href="#story">How India got here ↓</a>
      <p className="what-if-source">
        A scenario, not a forecast. It starts from what India imported from {monthName(data.window.from)} to {monthName(data.window.to)}
        {fuel.revisableFrom && `; figures from ${monthName(fuel.revisableFrom)} can still be revised`}. Source: {data.source}. These are
        days of imports, not days until India runs out: India also has its own fuel and stocks. Countries are as declared at
        customs. {tradingHubs(fuel)}
      </p>
    </section>
  );
}
