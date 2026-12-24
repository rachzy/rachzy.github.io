import { DownloadIcon, Flag } from "../components/icons";
import { resumes } from "../data/resumes";
import { rise } from "../utils/rise";
import styles from "./Resume.module.css";

export default function Resume() {
  return (
    <>
      <h1 className="visuallyHidden">Resume</h1>
      <div className={styles.buttons}>
        {resumes.map((r, i) => (
          <a
            key={r.id}
            href={r.href}
            download={r.downloadName}
            className={styles.button}
            {...rise(i * 2)}
          >
            <Flag code={r.flag} size={48} />
            <span className={styles.label}>{r.label}</span>
            <span className={styles.kind}>PDF</span>
            <DownloadIcon size={28} className={styles.download} />
          </a>
        ))}
      </div>
    </>
  );
}
