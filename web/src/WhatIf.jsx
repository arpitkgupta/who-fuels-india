import { useEffect, useState } from 'react';
import { readAddress, writeAddress } from './address.js';
import Flow from './flow/Flow.jsx';
import FuelSwitch from './flow/FuelSwitch.jsx';
import { cut } from './scenario/cut.js';
import { inWords } from './scenario/words.js';
import './what-if.css';

const monthName = (month) => new Date(`${month}-01T00:00:00Z`).toLocaleDateString('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });

/** The first screen: switch off a seller, see the picture and the words change together. */
export default function WhatIf({ data }) {
  const [view, setView] = useState(() => readAddress(window.location.search, data.fuels));
  const [filled, setFilled] = useState(true);
  const fuel = data.fuels.find((f) => f.id === view.fuelId);
  const result = view.off ? cut(fuel, view.off, { replaced: filled ? 100 : 0 }) : null;

  useEffect(() => {
    window.history.replaceState(null, '', window.location.pathname + writeAddress(view, data.fuels) + window.location.hash);
  }, [view, data]);

  return (
    <section className="what-if">
      <div className="what-if-words">
        <FuelSwitch fuels={data.fuels} current={fuel.id} onChange={(fuelId) => setView({ fuelId, off: null })} />
        <div aria-live="polite">{result ? <Lost words={inWords(fuel, result)} /> : <Question />}</div>
        {result && <WhoFills filled={filled} onChange={setFilled} />}
      </div>
      <div className="what-if-picture"><Flow fuel={fuel} result={result} onToggle={(country) => setView({ ...view, off: view.off === country ? null : country })} /></div>
      <a className="what-if-next" href="#story">How India got here ↓</a>
      <p className="what-if-source">
        A scenario, not a forecast. It starts from what India imported from {monthName(data.window.from)} to {monthName(data.window.to)}
        {fuel.revisableFrom && `; figures from ${monthName(fuel.revisableFrom)} can still be revised`}. Source: {data.source}. These are
        days of imports, not days until India runs out: India also has its own fuel and stocks.
      </p>
    </section>
  );
}

function Question() {
  return (
    <>
      <h1>Who fuels India?</h1>
      <p>Every line of light is a country selling India fuel. The wider the line, the more it sells.</p>
      <p><strong>Click a country to switch it off.</strong></p>
    </>
  );
}

function Lost({ words }) {
  return (
    <>
      <h1>{words.before}<em>{words.days}</em>{words.after}</h1>
      <p>{words.gap}</p>
      {words.record && <p className="what-if-more">{words.record}</p>}
      <p className="what-if-more">{words.bill}</p>
    </>
  );
}

function WhoFills({ filled, onChange }) {
  return (
    <div className="what-if-choice" role="group" aria-label="Who fills the gap">
      <button type="button" aria-pressed={filled} onClick={() => onChange(true)}>Others fill the gap</button>
      <button type="button" aria-pressed={!filled} onClick={() => onChange(false)}>Nobody does</button>
    </div>
  );
}
