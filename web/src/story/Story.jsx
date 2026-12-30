import Barrels from './Barrels.jsx';
import BillColumns from './BillColumns.jsx';
import CrudeLines from './CrudeLines.jsx';
import LngLines from './LngLines.jsx';
import { billFigures, billion, change, crudeFigures, dependencyFigures, lngFigures, monthName, percent } from './figures.js';
import './story.css';

function Part({ id, title, chart, children }) {
  return (
    <section className={`part part-${id}`} aria-labelledby={`story-${id}`}>
      <div className="words">
        <h2 id={`story-${id}`}>{title}</h2>
        {children}
      </div>
      {chart}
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

function Russia({ crudeShares }) {
  const { before, after, peak, now } = crudeFigures(crudeShares);
  return (
    <Part id="russia" title="Russia went from almost nothing to first place." chart={<CrudeLines crudeShares={crudeShares} />}>
      <p>
        In {before.year} Russia sold India {percent(before.Russia)} of its imported crude oil. A year later it was {percent(after.Russia)}.
        {peak.index !== now.index && ` Its highest was ${percent(peak.Russia)}, in ${peak.year}.`} In {now.year} it
        was {percent(now.Russia)}. Iraq, the largest seller before, went from {percent(before.Iraq)} to {percent(now.Iraq)}.
      </p>
    </Part>
  );
}

function Qatar({ lngShares }) {
  const { now, before, lowestUntilThen } = lngFigures(lngShares);
  return (
    <Part id="qatar" title={`In one year, Qatar’s share of India’s LNG fell from ${percent(before.Qatar)} to ${percent(now.Qatar)}.`}
      chart={<LngLines lngShares={lngShares} />}>
      <p>LNG is natural gas cooled until it is liquid, so that a ship can carry it.</p>
      <p>
        Until {monthName(before.month)}, Qatar had always sold India more than {Math.floor(lowestUntilThen)}% of it over any twelve
        months on this chart. In the twelve months to {monthName(now.month)} it was {percent(now.Qatar)}.
      </p>
      <p>
        Over the same year the United States went from {percent(before['United States'])} to {percent(now['United States'])}, and Oman
        from {percent(before.Oman)} to {percent(now.Oman)}. The records show the change, not the reason for it.
      </p>
    </Part>
  );
}

export default function Story({ story }) {
  return (
    <div className="story">
      <Dependency dependency={story.dependency} />
      <Bill bill={story.bill} />
      <Russia crudeShares={story.crudeShares} />
      <Qatar lngShares={story.lngShares} />
    </div>
  );
}
