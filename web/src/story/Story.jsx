import { usePhone } from '../Fold.jsx';
import Barrels from './Barrels.jsx';
import BillColumns from './BillColumns.jsx';
import CrudeLines from './CrudeLines.jsx';
import LngLines from './LngLines.jsx';
import TryLink from './TryLink.jsx';
import { billFigures, billion, change, crudeFigures, dependencyFigures, lngFigures, monthName, percent } from './figures.js';
import './story.css';

function Part({ id, title, chart, after, children }) {
  return (
    <section className={`part part-${id}`} aria-labelledby={`story-${id}`}>
      <div className="words">
        <h2 id={`story-${id}`}>{title}</h2>
        {children}
      </div>
      {chart}
      {after}
    </section>
  );
}

function Dependency({ dependency }) {
  const { first, now } = dependencyFigures(dependency);
  return (
    <Part id="barrels" title="Nine in ten barrels come from abroad." chart={<Barrels dependency={dependency} />}>
      <p>
        In {now.year}, {percent(now.crudeOil)} of India’s crude oil was imported, {change(first.crudeOil, now.crudeOil)}{' '}
        {percent(first.crudeOil)} in {first.year}. Coal went the other way: India digs most of its own.
      </p>
    </Part>
  );
}

function Bill({ bill }) {
  const { latest, dearest, millionADay, crudePart } = billFigures(bill);
  return (
    <Part id="bill" title={`In ${latest.year}, that fuel cost ${billion(latest.total)}.`} chart={<BillColumns bill={bill} />}>
      <p>That is US$&nbsp;{Math.round(millionADay)} million every day, for crude oil, liquefied gas and coal. Crude oil alone was {percent(crudePart)} of it.</p>
      <p>
        {dearest === latest ? 'No full year on record cost more.' : `The dearest full year was ${dearest.year}, at ${billion(dearest.total)}.`}
      </p>
    </Part>
  );
}

function Russia({ crudeShares, onTry }) {
  const { before, after, peak, now } = crudeFigures(crudeShares);
  return (
    <Part id="russia" title="Russia went from almost nothing to first place." chart={<CrudeLines crudeShares={crudeShares} />}
      after={<TryLink onTry={onTry} fuelId="crude_oil" off="Russia">Switch Russia off today</TryLink>}>
      <p>
        In {before.year} Russia sold India {percent(before.Russia)} of its imported crude oil. A year later it was {percent(after.Russia)}.
        {peak.index !== now.index && ` Its highest was ${percent(peak.Russia)}, in ${peak.year}.`} In {now.year} it
        was {percent(now.Russia)}. Iraq, the largest seller before, went from {percent(before.Iraq)} to {percent(now.Iraq)}.
      </p>
    </Part>
  );
}

function Qatar({ lngShares, onTry }) {
  const { now, before, lowestUntilThen } = lngFigures(lngShares);
  const phone = usePhone();
  const more = (
    <>
      <p>
        Until {monthName(before.month)}, Qatar had always sold India more than {Math.floor(lowestUntilThen)}% of it over any twelve
        months on this chart. In the twelve months to {monthName(now.month)} it was {percent(now.Qatar)}.
      </p>
      <p>
        Over the same year the United States went from {percent(before['United States'])} to {percent(now['United States'])}, and Oman
        from {percent(before.Oman)} to {percent(now.Oman)}. The records show the change, not the reason for it.
      </p>
    </>
  );
  return (
    <Part id="qatar" title={`In one year, Qatar’s share of India’s LNG fell from ${percent(before.Qatar)} to ${percent(now.Qatar)}.`}
      chart={<LngLines lngShares={lngShares} more={phone && more} />}>
      <p>LNG is natural gas cooled until it is liquid, so that a ship can carry it.</p>
      {!phone && more}
      <TryLink onTry={onTry} fuelId="lng" off="Qatar">Switch Qatar’s gas off today</TryLink>
    </Part>
  );
}

/** `onTry({ fuelId, off })` takes the visitor back to the picture and plays that switch-off. Without it there are no links back. */
export default function Story({ story, onTry }) {
  return (
    <div className="story">
      <Dependency dependency={story.dependency} />
      <Bill bill={story.bill} />
      <Russia crudeShares={story.crudeShares} onTry={onTry} />
      <Qatar lngShares={story.lngShares} onTry={onTry} />
    </div>
  );
}
