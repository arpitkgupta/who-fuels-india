import TryLink from './TryLink.jsx';
import './story.css';

/** The last window: a last thought with the way back to the picture, and `children` at its foot. Without `onTry`, only the foot. */
export default function Ending({ onTry, children }) {
  if (!onTry) return children ?? null;
  return (
    <div className="last-window">
      <section className="ending" aria-labelledby="ending-title">
        <h2 id="ending-title">Which one would India miss most?</h2>
        <TryLink onTry={onTry} fuelId="crude_oil" off={null}>Go back and switch one off</TryLink>
      </section>
      {children}
    </div>
  );
}
