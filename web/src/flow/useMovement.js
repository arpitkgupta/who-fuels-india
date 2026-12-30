import { useLayoutEffect, useRef, useState } from 'react';
import { MOVEMENT_ENDS, stateAt } from './movement.js';

const wantsNoMovement = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;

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
    let frame = requestAnimationFrame(function step() {
      const ms = performance.now() - began;
      show(stateAt(from, target, ms));
      if (ms < MOVEMENT_ENDS) frame = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(frame);
  }, [target]);

  return shown;
}
