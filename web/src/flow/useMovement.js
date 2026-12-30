import { useLayoutEffect, useRef, useState } from 'react';
import { movementEnds, stateAt, wantsNoMovement } from './movement.js';

/** Moves from what is on the screen now to `target` whenever `target` changes, and returns what to draw. */
export function useMovement(target) {
  const [shown, setShown] = useState(target);
  const onScreen = useRef(target);

  useLayoutEffect(() => {
    const show = (state) => { onScreen.current = state; setShown(state); };
    const from = onScreen.current;
    if (from === target) return undefined;
    if (wantsNoMovement()) { show(target); return undefined; }

    const began = performance.now();
    const ends = movementEnds(from, target);
    const step = () => {
      const ms = performance.now() - began;
      show(stateAt(from, target, ms));
      if (ms < ends) frame = requestAnimationFrame(step);
    };
    let frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target]);

  return shown;
}
