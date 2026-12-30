import { useId } from 'react';

/** Lines uncovered from `start` up to `x`, with a light where the pen is. Once `done`, they're just the lines. */
export default function Pen({ start, x, y, height, done, children }) {
  const id = useId();
  if (done) return <g>{children}</g>;
  return (
    <>
      <clipPath id={id}><rect x="-10" y="-20" width={x > start ? x + 10 : 0} height={height + 20} /></clipPath>
      <g className="uncovering" clipPath={`url(#${id})`}>{children}</g>
      <circle className="halo" cx={x} cy={y} r="18" />
      <circle className="lit" cx={x} cy={y} r="7" />
    </>
  );
}
