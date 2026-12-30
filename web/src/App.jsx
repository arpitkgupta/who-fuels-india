import { useEffect, useState } from 'react';
import { loadData } from './loadData.js';

export default function App() {
  const [whatIf, setWhatIf] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    loadData('what_if').then(setWhatIf, () => setFailed(true));
  }, []);

  if (failed) return <p role="alert">The figures could not be loaded. Please refresh the page.</p>;
  if (!whatIf) return <p>Loading…</p>;
  return (
    <main>
      <h1>Who fuels India?</h1>
      <ul>
        {whatIf.fuels.map((fuel) => <li key={fuel.id}>{fuel.label}: {fuel.suppliers.length} countries</li>)}
      </ul>
    </main>
  );
}
