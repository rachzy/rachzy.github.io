import type { CSSProperties } from "react";
import { Route, routeHref, ROUTES } from "../../hooks/useHashRoute";
import styles from "./Menu.module.css";

const labels: Record<Route, string> = {
  home: "Home",
  about: "About",
  projects: "Projects",
  resume: "Resume",
};

/** Where each word starts in the small-screen row (0-1), for equal gaps in Outfit. */
const rowStart: Record<Route, number> = {
  home: 0,
  about: 0.25,
  projects: 0.502,
  resume: 0.8,
};

/** The headline menu on Home; it shrinks to the side on the other pages. */
export default function Menu({ active }: { active: Route }) {
  return (
    <nav
      aria-label="Sections"
      className={styles.menu}
      data-compact={active !== "home"}
      style={
        {
          "--active": ROUTES.indexOf(active),
          "--at": rowStart[active],
        } as CSSProperties
      }
    >
      <div className={styles.glow} aria-hidden="true" />
      {ROUTES.map((route, i) => (
        <a
          key={route}
          href={routeHref(route)}
          className={styles.link}
          style={{ "--i": i, "--at": rowStart[route] } as CSSProperties}
          aria-current={route === active ? "page" : undefined}
        >
          <span className={styles.word}>{labels[route]}</span>
        </a>
      ))}
    </nav>
  );
}
