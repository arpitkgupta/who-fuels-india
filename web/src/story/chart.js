import { useEffect, useRef, useState } from 'react';

/** The real width of a chart in pixels, so its text keeps its size on every screen. */
export function useWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(1000);
  useEffect(() => {
    if (!window.ResizeObserver) return undefined;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.round(entry.contentRect.width)));
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}

/** Moves labels down just enough that no two are closer than `gap`. Takes and returns heights in the same order. */
export function spread(heights, gap) {
  const placed = [...heights];
  const order = heights.map((_, i) => i).sort((a, b) => heights[a] - heights[b]);
  order.forEach((label, i) => {
    if (i > 0) placed[label] = Math.max(placed[label], placed[order[i - 1]] + gap);
  });
  return placed;
}

export const linePath = (points) => `M${points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join('L')}`;
