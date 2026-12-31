import { useRef, useState } from 'react';
import Fold, { usePhone } from '../Fold.jsx';
import { countryInText } from '../scenario/words.js';
import { useReached } from '../story/drawing.js';
import { fallInWords, guessedRight, readFall } from './realFalls.js';
import { fuelInText, millions, periodInText } from './text.js';
import './proof.css';

/** Three falls that really happened, against what the what-if rule would have said. `proof` is the whole of proof.json. */
export default function RealFalls({ proof }) {
  const falls = proof.realFalls;
  const [chosen, setChosen] = useState(null);
  const chart = useRef(null);
  const reached = useReached(chart);
  const fall = falls[chosen ?? 0];
  const words = fallInWords(fall);
  const wrong = falls.filter((f) => !guessedRight(f)).length;
  const phone = usePhone();
  const lead = (
    <p className="proof-lead">
      The what-if assumes that when one country sells less, every other seller adds in proportion to its size. These falls
      really happened, so we can test that. In {wrong} of {falls.length}, the seller expected to add most wasn’t the one that did.
    </p>
  );

  return (
    <section className="proof-falls" aria-labelledby="proof-falls-title">
      <h2 id="proof-falls-title" className="proof-big">Does this rule work? It’s weak on who fills the gap.</h2>
      {!phone && lead}

      <div className="proof-choices" role="group" aria-label="Choose a real fall">
        {falls.map((f, i) => (
          <button key={f.country} type="button" aria-pressed={f === fall} onClick={() => setChosen(i)}>
            {f.country}’s {fuelInText(f.fuel)}
          </button>
        ))}
      </div>

      <div className="proof-fall">
        <div className="proof-words" aria-live="polite">
          <p>{words.loss}</p>
          <p className="proof-score">The rule gave <strong>{words.score}</strong> of that to the right sellers.</p>
          <p>{words.most}</p>
          <p className="proof-so">So read the what-if for the size of the problem, not for who would solve it.</p>
        </div>
        {/* A choice always replays the guess, then what happened: the key makes new bars. */}
        <div ref={chart} className={chosen === null ? reached : 'drawing'}>
          <Gains key={fall.country} fall={fall} source={proof.source} lead={phone && lead} />
        </div>
      </div>
    </section>
  );
}

const inMillions = (tonnes) => (tonnes < 50_000 ? 'almost none' : millions(tonnes));

function Gains({ fall, source, lead }) {
  const { gains } = readFall(fall);
  const widest = Math.max(...gains.flatMap((s) => [s.actualTonnes, s.expectedTonnes]));
  const width = (tonnes) => `${(tonnes / widest) * 100}%`;
  const title = `The ${gains.length} largest real gains, in million tonnes`;

  return (
    <>
      <p className="proof-chart-title" aria-hidden="true">{title}</p>
      <div aria-hidden="true">
        {gains.map((s, i) => (
          <div className="proof-gain" key={s.country} style={{ '--n': i }}>
            <span className="proof-name">{s.country}</span>
            <span className="proof-bar"><i className="proof-really" style={{ width: width(s.actualTonnes) }} /><b>{inMillions(s.actualTonnes)} really added</b></span>
            <span className="proof-bar"><i className="proof-expected" style={{ width: width(s.expectedTonnes) }} />{inMillions(s.expectedTonnes)} expected</span>
          </div>
        ))}
      </div>
      <div className="hidden-text"><table>
        <caption>{title}</caption>
        <thead><tr><th scope="col">Country</th><th scope="col">Really added</th><th scope="col">The rule expected</th></tr></thead>
        <tbody>
          {gains.map((s) => (
            <tr key={s.country}><th scope="row">{countryInText(s.country)}</th><td>{inMillions(s.actualTonnes)}</td><td>{inMillions(s.expectedTonnes)}</td></tr>
          ))}
        </tbody>
      </table></div>
      <Fold label="How we tested this">
        {lead}
        <p className="proof-source">
          Source: {source}, India’s customs records. {periodInText(fall.after)}, against {periodInText(fall.before)}. How much India
          bought in all changed too, so the gains need not add up to the loss.
        </p>
      </Fold>
    </>
  );
}
