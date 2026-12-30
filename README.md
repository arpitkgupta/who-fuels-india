# Who Fuels India?

India buys nine out of every ten barrels of its oil from other countries. What would it lose if one of them stopped selling?

**[Try it here](https://arpitkgupta.github.io/who-fuels-india/)**

On this site, each country that sells India oil, gas or coal is a line of light. Click one and it goes dark. The page tells you
how many days of imports are gone, and how much more the other countries would have to sell.

![The first screen with Russia switched off](docs/first-screen.png)

## Built with

- Python and pandas, to collect 1,716 downloads, clean them into 15 tables and compare the official sources with each other
- React and JavaScript, for the page and the what-if, which runs in the browser with no server
- SVG and CSS, for the picture, the charts and their movement, without a chart library
- pytest and Vitest: 204 tests, including one that checks that Python and JavaScript give the same 490 answers

## Try this

- Switch off Russia. 130 days of oil imports go, and every other seller would have to sell India 55% more to make up for it.
- Then choose "Nobody does" and see India stay dim.
- Change the fuel to gas and switch off Qatar.

Below that is a short story in four charts. One of them shows Russia going from 2% of India's crude oil imports in 2021-22
to 31% in 2025-26.

## Can you trust it?

It's arithmetic on past records, not a forecast. I tested its rule on three falls that really happened. It put 64%, 52% and 38%
of the lost fuel with the right sellers. Use it to see how big a problem is. Don't rely on it for who would solve it.

The figures come from 1,716 downloads, nearly all of them from Indian government websites. The checks found an official record
with coal at US$ 11 a tonne, when the months around it were US$ 57 to 84. Two official counts of the same oil are also
13.2 million tonnes apart. I don't know why, so the site shows both.

## Run it

You need [Node.js](https://nodejs.org) 24.

```
cd web
npm ci
npm run dev
```

Then open http://localhost:5173.

The website runs from this repository. The full government tables aren't in it, because their owner allows only small
parts to be passed on without permission. The code that collects them and links to every source are here.

## More detail

- [How it was made, and the mistakes on the way](docs/CASE_STUDY.md)
- [How it works inside](ARCHITECTURE.md)
- [How the figures are made, and their limits](docs/methodology.md)
- [Where each figure comes from](docs/source_register.md)

Data: DGCI&S (through TradeStat), PPAC, Ministry of Coal, Coal Controller and MoSPI, Government of India.
Font: Red Hat Display, under the SIL Open Font License.

The code is under the [MIT licence](LICENSE). That doesn't cover the government figures, which belong to their publishers.
