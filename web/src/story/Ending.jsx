import TryLink from './TryLink.jsx';
import './story.css';

/** The last thought, and the way back to the picture. Without `onTry` there's nowhere to go, so it isn't there. */
export default function Ending({ onTry }) {
  if (!onTry) return null;
  return (
    <section className="ending" aria-labelledby="ending-title">
      <h2 id="ending-title">Which one would India miss most?</h2>
      <TryLink onTry={onTry} fuelId="crude_oil" off={null}>Go back and switch one off</TryLink>
    </section>
  );
}
