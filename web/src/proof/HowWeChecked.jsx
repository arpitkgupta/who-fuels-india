import { useRef } from 'react';
import { countryInText } from '../scenario/words.js';
import { useReached } from '../story/drawing.js';
import { gapInText, monthSlots, monthsHeld, readCoal, readOil } from './checks.js';
import { fuelInText, millions, monthInText } from './text.js';
import './proof.css';

/** Three things the checks turned up. `checks` is the part of proof.json with that name. */
export default function HowWeChecked({ checks }) {
  return (
    <section className="proof-checks" aria-labelledby="proof-checks-title">
      <div className="proof-first">
        <h2 id="proof-checks-title">How we checked</h2>
        <p className="proof-lead">Three things the checks turned up.</p>
        <PartYear check={checks.partYear} />
      </div>
      <OddCoal check={checks.southAfricanCoal} />
      <TwoCounts check={checks.oilSources} />
    </section>
  );
}

function PartYear({ check }) {
  const { country, fuel, year, tonnes, tonnesYearBefore, monthsHeldInYearBefore: held, wrongChangePercent } = check;
  const strike = useRef(null);
  const reached = useReached(strike);
  const wrong = `${Math.round(wrongChangePercent).toLocaleString('en-US')}%`;
  const slots = monthSlots(held);
  return (
    <article className="proof-check">
      <div className="proof-words">
        <h3 className="proof-wrong">
          <span className="proof-verdict">Wrong:</span> <del ref={strike} className={reached}>{wrong}</del>
        </h3>
        <p>
          An earlier version of this site said India bought {wrong} more {fuelInText(fuel)} from {countryInText(country)} in {year}. The records can’t show that.
        </p>
        <p>
          We had set {slots.length} months against {held}. Our records of the year before hold only {monthsHeld(year, held)}.
          Now a part year is never compared with a full one.
        </p>
      </div>
      <Drawing>
        <MonthRow label="The year before" slots={slots} tonnes={tonnesYearBefore} />
        <MonthRow label={year} slots={monthSlots(slots.length)} tonnes={tonnes} />
        <figcaption className="proof-source">
          Each square is a month, April to March. Source: TradeStat, {fuelInText(fuel)} from {countryInText(country)}.
        </figcaption>
      </Drawing>
    </article>
  );
}

/** A figure that draws itself when the visitor reaches it. */
function Drawing({ children }) {
  const figure = useRef(null);
  return <figure ref={figure} className={`proof-drawing ${useReached(figure)}`}>{children}</figure>;
}

function MonthRow({ label, slots, tonnes }) {
  const held = slots.filter(Boolean).length;
  return (
    <div className="proof-months">
      <p><b>{label}:</b> {held} months of records, {millions(tonnes)} million tonnes</p>
      <div className="proof-slots" aria-hidden="true">{slots.map((has, i) => <i key={i} className={has ? 'proof-held' : ''} style={{ '--n': i }} />)}</div>
    </div>
  );
}

function OddCoal({ check }) {
  const coal = readCoal(check);
  const month = monthInText(check.month);
  const dollars = (price) => `US$ ${Math.round(price)}`;
  return (
    <article className="proof-check">
      <div className="proof-words">
        <h3 className="proof-big">One month of coal at {dollars(coal.price)} a tonne</h3>
        <p>
          In the months around it, {countryInText(check.country)}’s coal cost {dollars(coal.lowestOther)} to {Math.round(coal.highestOther)}.
          The record for {month} lists {millions(coal.tonnes)} million tonnes; no month near it has more than {millions(coal.mostOther)} million.
          The weight and the value can’t both be right.
        </p>
        <p>
          We didn’t change the record. We marked it as suspect and left it out of the what-if.
        </p>
      </div>
      <Drawing>
        <ol className="proof-columns">
          {check.months.map((m, i) => {
            const [name, year] = monthInText(m).split(' ');
            return (
              <li key={m} className={i === coal.odd ? 'proof-odd' : ''} style={{ '--n': i }}>
                <b>{Math.round(check.usdPerTonne[i])}</b>
                <i aria-hidden="true" style={{ height: `${(check.usdPerTonne[i] / coal.highestOther) * 13}rem` }} />
                <span><abbr title={name}>{name.slice(0, 3)}</abbr><br />{year}</span>
              </li>
            );
          })}
        </ol>
        <figcaption className="proof-source">
          US$ a tonne, steam coal from {countryInText(check.country)}. Source: TradeStat. India’s total there for that financial year, all coal but
          coking, is {check.aboveCoalDirectoryMillionTonnes.toFixed(1)} million tonnes above the government’s Coal Directory.
        </figcaption>
      </Drawing>
    </article>
  );
}

function TwoCounts({ check }) {
  const { latest, higher, earlier, days } = readOil(check);
  const gap = Math.abs(latest.gap).toFixed(1);
  const both = Math.min(latest.tradeStat, latest.ppac);
  const most = Math.max(latest.tradeStat, latest.ppac);
  return (
    <article className="proof-check">
      <div className="proof-words">
        <h3 className="proof-big">Two official counts of the same oil, {gap} million tonnes apart</h3>
        <p>
          For {latest.year}, {higher} is higher by about {days} days of oil imports. <b>We don’t know why.</b> The gap used to be
          smaller: {earlier.map(gapInText).join('; ')}.
        </p>
        <p>We changed neither figure. The what-if uses TradeStat, because it lists the countries.</p>
      </div>
      <Drawing>
        {[['TradeStat', latest.tradeStat, 'customs records'], ['PPAC', latest.ppac, 'the Oil Ministry’s data office']].map(([name, count, who]) => (
          <div className="proof-count" key={name}>
            <p>
              <span><b>{name}</b>, {who}: {count.toFixed(1)} million tonnes</span>
              {count > both && <b className="proof-apart">{gap} more</b>}
            </p>
            <div aria-hidden="true">
              <i style={{ width: `${(both / most) * 100}%` }} />
              {count > both && <i className="proof-extra" style={{ width: `${((count - both) / most) * 100}%` }} />}
            </div>
          </div>
        ))}
        <figcaption className="proof-source">
          Crude oil India imported, April to March {latest.year}. Sources: TradeStat; PPAC, whose figures are provisional.
        </figcaption>
      </Drawing>
    </article>
  );
}
