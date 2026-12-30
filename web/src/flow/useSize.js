import { useLayoutEffect, useRef, useState } from 'react';

/** Keeps the size of an element, so the picture can fill whatever space the page gives it. */
export function useSize() {
  const ref = useRef(null);
  const [size, setSize] = useState({ width: 860, height: 600 });

  useLayoutEffect(() => {
    const element = ref.current;
    const measure = () => {
      if (element.clientWidth) setSize({ width: element.clientWidth, height: element.clientHeight });
    };
    measure();
    if (!window.ResizeObserver) return undefined; // the test browser doesn't have one
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  return [ref, size];
}
