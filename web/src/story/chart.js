import { useLayoutEffect, useRef, useState } from 'react';

/** The chart's real width in pixels, so its text keeps its size, and the window's height, so it can fill a big screen. */
export function useChartSize() {
  const ref = useRef(null);
  const [size, setSize] = useState({ width: 1000, windowHeight: 0 });

  useLayoutEffect(() => {
    // Not innerHeight: on a phone that changes when the address bar slides away, and every chart would jump.
    const measure = () => setSize((old) => {
      const width = ref.current.clientWidth || old.width;
      const windowHeight = document.documentElement.clientHeight;
      return width === old.width && windowHeight === old.windowHeight ? old : { width, windowHeight };
    });
    measure();
    window.addEventListener('resize', measure);
    const observer = window.ResizeObserver && new ResizeObserver(measure);
    observer?.observe(ref.current);
    return () => { window.removeEventListener('resize', measure); observer?.disconnect(); };
  }, []);

  return [ref, size.width, size.windowHeight];
}

export const between = (least, value, most) => Math.min(most, Math.max(least, value));

/** `part` is how much of the window a chart takes beside its words. On a phone the words are above it, so it gets less. */
export const chartHeight = (width, windowHeight, part, most) => (
  width < 700 ? between(230, windowHeight * 0.38, 380) : between(380, windowHeight * part, most));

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
