import { act, renderHook } from "@testing-library/react";
import { mockMatchMedia } from "../testUtils";
import type { Route } from "./useHashRoute";
import { LEAVE_MS, useRouteTransition } from "./useRouteTransition";

beforeEach(() => {
  mockMatchMedia(false);
  jest.useFakeTimers();
});
afterEach(() => jest.useRealTimers());

function setup(route: Route) {
  return renderHook(({ r }) => useRouteTransition(r), {
    initialProps: { r: route },
  });
}

test("moves down the menu, then back up", () => {
  const { result, rerender } = setup("home");
  rerender({ r: "projects" });
  expect(result.current).toEqual({ shown: "home", leaving: true, direction: 1 });
  act(() => {
    jest.advanceTimersByTime(LEAVE_MS);
  });
  expect(result.current).toEqual({ shown: "projects", leaving: false, direction: 1 });
  rerender({ r: "about" });
  expect(result.current).toEqual({ shown: "projects", leaving: true, direction: -1 });
  act(() => {
    jest.advanceTimersByTime(LEAVE_MS);
  });
  expect(result.current).toEqual({ shown: "about", leaving: false, direction: -1 });
});

test("a second click while leaving goes straight to the last page", () => {
  const { result, rerender } = setup("home");
  rerender({ r: "about" });
  act(() => {
    jest.advanceTimersByTime(LEAVE_MS / 2);
  });
  rerender({ r: "resume" });
  act(() => {
    jest.advanceTimersByTime(LEAVE_MS);
  });
  expect(result.current.shown).toBe("resume");
  expect(result.current.leaving).toBe(false);
});
