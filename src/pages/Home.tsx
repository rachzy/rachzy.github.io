import { profile } from "../data/profile";
import { socials } from "../data/socials";
import { socialIcons } from "../components/icons";
import { rise } from "../utils/rise";
import styles from "./Home.module.css";

export default function Home() {
  return (
    <>
      <div className={styles.intro}>
        <p className={styles.tagline} {...rise(4)}>
          {profile.tagline}
        </p>
        <p className={styles.love} {...rise(5)}>
          <svg width="18" height="18" viewBox="0 0 16 16" aria-hidden="true">
            <path
              d="M8 13.6C8 13.6 2.2 10.2 2.2 6.4A3.1 3.1 0 0 1 8 4.9a3.1 3.1 0 0 1 5.8 1.5C13.8 10.2 8 13.6 8 13.6z"
              fill="var(--accent)"
            />
          </svg>
          <span>{profile.interests}</span>
        </p>
      </div>
      <div className={styles.footer}>
        <nav aria-label="Social links" className={styles.socials}>
          {socials.map((s, i) => {
            const Icon = socialIcons[s.id];
            return (
              <a
                key={s.id}
                href={s.href}
                aria-label={s.label}
                className={styles.social}
                {...rise(6 + i)}
                {...(s.external
                  ? { target: "_blank", rel: "noopener noreferrer" }
                  : {})}
              >
                <Icon size={26} />
              </a>
            );
          })}
        </nav>
        <p className={styles.note} {...rise(12)}>
          {profile.note}
        </p>
      </div>
    </>
  );
}
