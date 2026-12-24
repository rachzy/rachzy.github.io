import { useRef } from "react";
import type { Route } from "../../hooks/useHashRoute";
import { usePointerDrift } from "../../hooks/usePointerDrift";
import { useReducedMotion } from "../../hooks/useReducedMotion";
import styles from "./Background.module.css";

export default function Background({ route }: { route: Route }) {
  const reduced = useReducedMotion();
  const root = useRef<HTMLDivElement>(null);
  usePointerDrift(root, !reduced);
  const base = `${process.env.PUBLIC_URL}/media`;
  const poster = `${base}/killua-poster.jpg`;
  return (
    <div ref={root} className={styles.root} data-route={route} aria-hidden="true">
      <div className={styles.sky} />
      <div className={styles.camera}>
        <div className={styles.drift}>
          {reduced ? (
            <img className={styles.hero} src={poster} alt="" />
          ) : (
            <video
              className={styles.hero}
              autoPlay
              loop
              muted
              playsInline
              preload="auto"
              aria-hidden="true"
              poster={poster}
            >
              <source src={`${base}/killua.webm`} type='video/webm; codecs="vp9"' />
              <source src={`${base}/killua.mp4`} type="video/mp4" />
            </video>
          )}
        </div>
        {/* remounted when entering or leaving Home: a short surge of light */}
        <div key={route === "home" ? "home" : "page"} className={styles.surge} />
      </div>
      <div className={styles.scrimHome} />
      <div className={styles.scrimPage} />
    </div>
  );
}
