import type { CSSProperties } from "react";

/**
 * Props for an element that slides in with its page and out again when the page
 * leaves (styles in index.css). `order` staggers it after its siblings.
 */
export function rise(order: number): {
  "data-rise": string;
  style: CSSProperties;
} {
  return { "data-rise": "", style: { "--n": order } as CSSProperties };
}
