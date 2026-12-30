// How a chart draws itself, once, when the visitor reaches it. A chart that never gets the chance is simply finished.
import { useEffect, useLayoutEffect, useState } from 'react';

const ENOUGH = 0.75; // this much of the chart is in view, or it fills this much of a small window
const STEPS = Array.from({ length: 21 }, (_, i) => i / 20);

const wantsNoMovement = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;

/** 'finished', or 'waiting' until the element is reached and 'drawing' from then on. */
export function useReached(ref) {
  const [stage, setStage] = useState('finished');

  // A layout effect, so that a chart further down is never painted finished first.
  useLayoutEffect(() => {
    if (!window.IntersectionObserver || wantsNoMovement()) return undefined;
    const { top, bottom } = ref.current.getBoundingClientRect();
    if (top < window.innerHeight && bottom > 0) return undefined; // emptying a chart someone is looking at would be worse

    setStage('waiting');
    const observer = new IntersectionObserver(([{ intersectionRatio, intersectionRect, rootBounds }]) => {
      const fills = rootBounds && intersectionRect.height >= rootBounds.height * ENOUGH;
      if (intersectionRatio < ENOUGH && !fills) return;
      observer.disconnect();
      setStage('drawing');
    }, { threshold: STEPS, rootMargin: '0px 0px -12% 0px' });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [ref]);

  return stage;
}

const ease = (part) => part * part * (3 - 2 * part);

/** Where the pen is after `ms`, counted in points along the line. Each run is { to, takes, hold }: the point it ends on, then its times. */
export function penAt(ms, runs) {
  let from = 0;
  let left = ms;
  for (const { to, takes, hold = 0 } of runs) {
    if (left < takes) return from + (to - from) * ease(Math.max(0, left) / takes);
    if (left < takes + hold) return to;
    left -= takes + hold;
    from = to;
  }
  return from;
}

/** The height of a line between two of its points, so a dot can ride along it. */
export function valueAt(values, pen) {
  const i = Math.floor(pen);
  return i >= values.length - 1 ? values.at(-1) : values[i] + (values[i + 1] - values[i]) * (pen - i);
}

/** Moves the pen along `runs` once the chart is reached. The place is in points, not pixels, so a resize halfway does no harm. */
export function usePen(stage, runs) {
  const [ms, setMs] = useState(0);
  const ends = runs.reduce((sum, { takes, hold = 0 }) => sum + takes + hold, 0);

  useEffect(() => {
    if (stage !== 'drawing') return undefined;
    const began = performance.now();
    let frame = requestAnimationFrame(function step() {
      const passed = performance.now() - began;
      setMs(passed);
      if (passed < ends) frame = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(frame);
  }, [stage, ends]);

  return stage === 'finished' ? runs.at(-1).to : penAt(ms, runs);
}
