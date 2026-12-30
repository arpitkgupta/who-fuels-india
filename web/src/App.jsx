import { useEffect, useMemo, useRef, useState } from 'react';
import { readAddress } from './address.js';
import { wantsNoMovement } from './flow/movement.js';
import { loadData } from './loadData.js';
import HowWeChecked from './proof/HowWeChecked.jsx';
import RealFalls from './proof/RealFalls.jsx';
import Sources from './proof/Sources.jsx';
import Ending from './story/Ending.jsx';
import Story from './story/Story.jsx';
import WhatIf from './WhatIf.jsx';

/** null while loading, then the file's contents, or 'failed'. */
function useData(name) {
  const [data, setData] = useState(null);
  useEffect(() => {
    let wanted = true; // React's development mode asks twice, and a second copy would start the picture's movement again
    const keep = (result) => { if (wanted) setData(result); };
    loadData(name).then(keep, () => keep('failed'));
    return () => { wanted = false; };
  }, [name]);
  return data;
}

function Loaded({ data, children }) {
  if (data === 'failed') return <p className="notice" role="alert">These figures could not be loaded. Please refresh the page.</p>;
  if (!data) return <p className="notice">Loading…</p>;
  return children(data);
}

const LOOK_FIRST = 700; // long enough to take in the picture before something in it changes

/** Calls `then` once the element is back on the screen. Returns a way to cancel. */
function whenInView(element, then) {
  let timer;
  const observer = new IntersectionObserver(([entry]) => {
    clearTimeout(timer);
    if (entry.isIntersecting) timer = setTimeout(then, LOOK_FIRST);
  }, { threshold: 1 });
  observer.observe(element);
  return () => { clearTimeout(timer); observer.disconnect(); };
}

export default function App() {
  const whatIf = useData('what_if');
  const story = useData('story');
  const proof = useData('proof');
  const heading = useRef(null);
  const fuels = whatIf?.fuels;

  // The first screen shows what the address asked for until something is chosen on the page.
  const arrivedWith = useMemo(() => fuels && readAddress(window.location.search, fuels), [fuels]);
  const [chosen, setChosen] = useState(null);
  const [next, setNext] = useState(null); // asked for from further down the page; waits until the picture is in view
  const show = (view) => { setNext(null); setChosen(view); };

  useEffect(() => {
    if (!next || !fuels || !heading.current) return undefined;
    return whenInView(heading.current, () => show(next));
  }, [next, fuels]);

  // Back and Forward change the address, so the page has to follow it. A jump within the page also lands here, with the same view.
  useEffect(() => {
    if (!fuels) return undefined;
    const follow = () => {
      const asked = readAddress(window.location.search, fuels);
      setNext(null);
      setChosen((now) => {
        const { fuelId, off } = now ?? arrivedWith;
        return asked.fuelId === fuelId && asked.off === off ? now : asked;
      });
    };
    window.addEventListener('popstate', follow);
    return () => window.removeEventListener('popstate', follow);
  }, [fuels, arrivedWith]);

  /** For links further down: go up to the picture and switch this country off there. */
  function onTry(view) {
    const atOnce = wantsNoMovement() || !window.IntersectionObserver;
    setChosen(atOnce ? view : { ...view, off: null });
    setNext(atOnce ? null : view);
    window.history.replaceState(null, '', window.location.pathname + window.location.search); // the visitor is leaving #story
    heading.current?.focus({ preventScroll: true });
    window.scrollTo({ top: 0, behavior: wantsNoMovement() ? 'instant' : 'smooth' });
  }

  return (
    <main>
      <Loaded data={whatIf}>
        {(data) => <WhatIf data={data} view={chosen ?? arrivedWith} onView={show} plays={chosen !== null} heading={heading} />}
      </Loaded>
      <Loaded data={story}>{(data) => <div id="story"><Story story={data} onTry={onTry} /></div>}</Loaded>
      <Loaded data={proof}>{(data) => <><RealFalls proof={data} /><HowWeChecked checks={data.checks} /></>}</Loaded>
      <Ending onTry={onTry}><Sources /></Ending>
    </main>
  );
}
