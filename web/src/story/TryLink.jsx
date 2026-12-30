/** A way back up to the picture. It looks like a link but changes the page it's on, so it's a button. */
export default function TryLink({ onTry, fuelId, off, children }) {
  if (!onTry) return null;
  return (
    <button type="button" className="try-link" onClick={() => onTry({ fuelId, off })}>
      <span>{children}</span> <span className="try-arrow" aria-hidden="true">↑</span>
    </button>
  );
}
