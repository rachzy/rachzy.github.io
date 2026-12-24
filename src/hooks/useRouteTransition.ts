import { useEffect, useState } from "react";
import { Route, ROUTES } from "./useHashRoute";
import { useReducedMotion } from "./useReducedMotion";

/** Keep in sync with --leave in index.css. */
export const LEAVE_MS = 200;

export type Direction = 1 | -1;

/**
 * Keeps showing the previous route while its content leaves, then swaps to the
 * new one (which enters via CSS). `direction` is 1 when moving down the menu and
 * -1 when moving up. With reduced motion the swap is immediate.
 */
export function useRouteTransition(route: Route): {
  shown: Route;
  leaving: boolean;
  direction: Direction;
} {
  const reduced = useReducedMotion();
  const [state, setState] = useState<{ shown: Route; direction: Direction }>({
    shown: route,
    direction: 1,
  });
  const { shown } = state;
  const direction: Direction =
    route === shown
      ? state.direction
      : ROUTES.indexOf(route) > ROUTES.indexOf(shown)
      ? 1
      : -1;

  useEffect(() => {
    if (route === shown) return;
    const swap = () => setState({ shown: route, direction });
    if (reduced) {
      swap();
      return;
    }
    const id = window.setTimeout(swap, LEAVE_MS);
    return () => window.clearTimeout(id);
  }, [route, shown, direction, reduced]);

  return { shown, leaving: route !== shown && !reduced, direction };
}
