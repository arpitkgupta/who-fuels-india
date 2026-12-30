import { useRef } from 'react';
import { useReached } from './drawing.js';
import TryLink from './TryLink.jsx';
import './story.css';

/** The last window: a last thought with the way back to the picture, and `children` at its foot. Without `onTry`, only the foot. */
export default function Ending({ onTry, children }) {
  return onTry ? <LastWindow onTry={onTry}>{children}</LastWindow> : children ?? null;
}

const QUESTION = 'Which one would India miss most?';

function LastWindow({ onTry, children }) {
  const title = useRef(null);
  const words = QUESTION.split(' ');
  return (
    <div className="last-window">
      <section className="ending" aria-labelledby="ending-title">
        <h2 id="ending-title" ref={title} className={useReached(title)}>
          {words.map((word, i) => [i > 0 && ' ', <span key={word} style={{ '--n': i }}>{word}</span>])}
        </h2>
        <TryLink onTry={onTry} fuelId="crude_oil" off={null}>Go back and switch one off</TryLink>
      </section>
      {children}
    </div>
  );
}
