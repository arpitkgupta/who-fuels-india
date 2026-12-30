import { useEffect, useState } from 'react';
import { loadData } from './loadData.js';
import HowWeChecked from './proof/HowWeChecked.jsx';
import RealFalls from './proof/RealFalls.jsx';
import Sources from './proof/Sources.jsx';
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

export default function App() {
  const whatIf = useData('what_if');
  const story = useData('story');
  const proof = useData('proof');
  return (
    <main>
      <Loaded data={whatIf}>{(data) => <WhatIf data={data} />}</Loaded>
      <Loaded data={story}>{(data) => <div id="story"><Story story={data} /></div>}</Loaded>
      <Loaded data={proof}>{(data) => <><RealFalls proof={data} /><HowWeChecked checks={data.checks} /></>}</Loaded>
      <Sources />
    </main>
  );
}
