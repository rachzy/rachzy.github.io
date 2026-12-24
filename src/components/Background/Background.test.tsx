import { render } from "@testing-library/react";
import Background from "./Background";
import { mockMatchMedia } from "../../testUtils";

test("renders a muted looping video with webm then mp4", () => {
  mockMatchMedia(false);
  const { container } = render(<Background route="home" />);
  const video = container.querySelector("video") as HTMLVideoElement;
  expect(video).not.toBeNull();
  expect(video.muted).toBe(true);
  expect(video.loop).toBe(true);
  expect(video.autoplay).toBe(true);
  expect(video).toHaveAttribute("playsinline");
  const types = Array.from(video.querySelectorAll("source")).map((s) =>
    s.getAttribute("type")
  );
  expect(types).toEqual(['video/webm; codecs="vp9"', "video/mp4"]);
});

test("reduced motion shows the poster instead of the video", () => {
  mockMatchMedia(true);
  const { container } = render(<Background route="home" />);
  expect(container.querySelector("video")).toBeNull();
  const img = container.querySelector("img") as HTMLImageElement;
  expect(img.getAttribute("src")).toMatch(/killua-poster\.jpg$/);
  expect(img).toHaveAttribute("alt", "");
});

test("keeps the same video when the route changes, so it glides", () => {
  mockMatchMedia(false);
  const { container, rerender } = render(<Background route="home" />);
  const video = container.querySelector("video");
  rerender(<Background route="about" />);
  expect(container.querySelector("video")).toBe(video);
  expect(container.firstChild).toHaveAttribute("data-route", "about");
});

test("only entering or leaving Home replays the surge of light", () => {
  mockMatchMedia(false);
  const { container, rerender } = render(<Background route="about" />);
  const surge = () => container.querySelector(".surge");
  const first = surge();
  expect(first).not.toBeNull();
  rerender(<Background route="projects" />);
  expect(surge()).toBe(first);
  rerender(<Background route="home" />);
  expect(surge()).not.toBe(first);
});
