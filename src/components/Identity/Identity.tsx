/* eslint-disable jsx-a11y/img-redundant-alt -- the spec mandates this alt text */
import { profile } from "../../data/profile";
import styles from "./Identity.module.css";

/** Photo and name. Full size on Home, smaller on the other pages. */
export default function Identity({
  compact,
  heading,
}: {
  compact: boolean;
  /** Whether the name is the page's h1. */
  heading: boolean;
}) {
  const Name = heading ? "h1" : "p";
  return (
    <div className={styles.identity} data-compact={compact}>
      <img
        className={styles.avatar}
        src={`${process.env.PUBLIC_URL}/images/pfp.jpg`}
        alt="Henrique's profile picture, Killua from Hunter x Hunter"
        width={80}
        height={80}
      />
      <div>
        {/* the wrapper stays while the tag inside it changes, so it can animate */}
        <div className={styles.nameBox}>
          <Name className={styles.name}>{profile.handle}</Name>
        </div>
        <p className={styles.fullName} aria-hidden={compact}>
          {profile.fullName}
        </p>
      </div>
    </div>
  );
}
