import { RefObject, useEffect } from "react";

/**
 * Sets --px and --py (-1 to 1, eased) on the element from the pointer position,
 * so layers can drift with the mouse. Does nothing on touch screens.
 */
export function usePointerDrift(ref: RefObject<HTMLElement>, enabled: boolean) {
  useEffect(() => {
    const el = ref.current;
    if (!el || !enabled || !window.matchMedia?.("(pointer: fine)").matches) return;
    let frame = 0;
    let x = 0;
    let y = 0;
    let toX = 0;
    let toY = 0;
    const step = () => {
      x += (toX - x) * 0.06;
      y += (toY - y) * 0.06;
      el.style.setProperty("--px", x.toFixed(4));
      el.style.setProperty("--py", y.toFixed(4));
      const settled = Math.abs(toX - x) + Math.abs(toY - y) < 0.002;
      frame = settled ? 0 : requestAnimationFrame(step);
    };
    const onMove = (e: PointerEvent) => {
      toX = (e.clientX / window.innerWidth) * 2 - 1;
      toY = (e.clientY / window.innerHeight) * 2 - 1;
      if (!frame) frame = requestAnimationFrame(step);
    };
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => {
      window.removeEventListener("pointermove", onMove);
      cancelAnimationFrame(frame);
      el.style.removeProperty("--px");
      el.style.removeProperty("--py");
    };
  }, [ref, enabled]);
}
