import { render, screen } from "@testing-library/react";
import Menu from "./Menu";

test("links in order with hrefs", () => {
  render(<Menu active="home" />);
  const links = screen.getAllByRole("link");
  expect(links.map((l) => l.textContent)).toEqual([
    "Home",
    "About",
    "Projects",
    "Resume",
  ]);
  expect(links.map((l) => l.getAttribute("href"))).toEqual([
    "#/",
    "#/about",
    "#/projects",
    "#/resume",
  ]);
});

test("only the active link is current", () => {
  render(<Menu active="projects" />);
  const current = screen
    .getAllByRole("link")
    .filter((l) => l.getAttribute("aria-current") === "page");
  expect(current.map((l) => l.textContent)).toEqual(["Projects"]);
});

test("the same link elements survive a page change, so they can animate", () => {
  const { rerender } = render(<Menu active="home" />);
  const before = screen.getAllByRole("link");
  expect(screen.getByRole("navigation")).toHaveAttribute("data-compact", "false");
  rerender(<Menu active="about" />);
  expect(screen.getAllByRole("link")).toEqual(before);
  expect(screen.getByRole("navigation")).toHaveAttribute("data-compact", "true");
});
