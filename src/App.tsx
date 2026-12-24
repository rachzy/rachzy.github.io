import type { ComponentType, CSSProperties } from "react";
import Background from "./components/Background/Background";
import Identity from "./components/Identity/Identity";
import Menu from "./components/Menu/Menu";
import { Route, useHashRoute } from "./hooks/useHashRoute";
import { useRouteTransition } from "./hooks/useRouteTransition";
import styles from "./App.module.css";
import About from "./pages/About";
import Home from "./pages/Home";
import Projects from "./pages/Projects";
import Resume from "./pages/Resume";

const pages: Record<Route, ComponentType> = {
  home: Home,
  about: About,
  projects: Projects,
  resume: Resume,
};

export default function App() {
  const route = useHashRoute();
  const { shown, leaving, direction } = useRouteTransition(route);
  const Page = pages[shown];
  // The background, name and menu follow the click at once and never remount,
  // so they glide. The page content leaves first, then the new one comes in.
  return (
    <>
      <Background route={route} />
      <Identity compact={route !== "home"} heading={shown === "home"} />
      <Menu active={route} />
      <main
        key={shown}
        className={styles.page}
        data-route={shown}
        data-leaving={leaving ? "" : undefined}
        style={{ "--dir": direction } as CSSProperties}
      >
        <Page />
      </main>
    </>
  );
}
