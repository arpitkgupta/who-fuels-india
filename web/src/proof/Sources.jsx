import './proof.css';

// The same pages as in docs/source_register.md.
const PUBLISHERS = [
  { name: 'DGCI&S, through TradeStat', what: 'what India buys, from which country, and for how much',
    links: [['TradeStat import data', 'https://tradestat.commerce.gov.in/meidb/commodity_wise_all_countries_import']] },
  { name: 'Petroleum Planning & Analysis Cell (PPAC)', what: 'India’s oil and gas, imported and its own',
    links: [['Imports', 'https://ppac.gov.in/import-export'], ['Oil production', 'https://ppac.gov.in/production/indigenous-crude-oil'], ['Gas production', 'https://ppac.gov.in/natural-gas/production']] },
  { name: 'Ministry of Coal', what: 'coal imported and mined',
    links: [['Production and supplies', 'https://coal.gov.in/major-statistics/production-and-supplies'], ['Monthly statistics', 'https://coal.gov.in/public-information/monthly-statistics-at-glance']] },
  { name: 'Coal Controller', what: 'coal mined, by type and year',
    links: [['Coal Directory of India', 'https://www.coalcontroller.gov.in/files/annual_coal_directories_document/28-11-2025a-stc.pdf']] },
  { name: 'Ministry of Statistics (MoSPI)', what: 'how much oil and gas India produced and imported each year',
    links: [['Energy Statistics India', 'https://www.mospi.gov.in/uploads/publications_reports/publications_reports1776236408576_e41fac2e-cde2-4002-9055-aa42a4140c25_Energy_Statistics_India_2026_Final.pdf']] },
];

/** Who published the figures, and where to get them in full. */
export default function Sources() {
  return (
    <section className="proof-sources" aria-labelledby="proof-sources-title">
      <h2 id="proof-sources-title">Want the full figures? Get them from the source.</h2>
      <p>
        Everything here is worked out from figures that these Indian government offices publish. This site shows only small parts of them.
      </p>
      <ul>
        {PUBLISHERS.map(({ name, what, links }) => (
          <li key={name}>
            <b>{name}</b>: {what}.
            <span>{links.map(([label, href]) => <a key={href} href={href}>{label}</a>)}</span>
          </li>
        ))}
      </ul>
      <p className="proof-maker">
        Made by Arpit Kumar Gupta. <a href="https://github.com/arpitkgupta/who-fuels-india">See the code on GitHub</a>
      </p>
    </section>
  );
}
