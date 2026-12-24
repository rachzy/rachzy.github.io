import { aboutRows } from "../data/profile";
import { rise } from "../utils/rise";
import styles from "./About.module.css";

export default function About() {
  return (
    <>
      <h1 className="visuallyHidden">About</h1>
      <dl className={styles.list}>
        {aboutRows.map((row, i) => (
          <div key={row.label} className={styles.row} {...rise(i)}>
            <dt className={styles.label}>{row.label}</dt>
            <dd className={styles.value}>{row.value}</dd>
          </div>
        ))}
      </dl>
    </>
  );
}
