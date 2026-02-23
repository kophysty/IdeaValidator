import { useEffect, useState, useRef, type ReactNode } from "react";

// ---------------------------------------------------------------------------
// ScreenTransition — Smooth fade/slide transition between wizard steps
// ---------------------------------------------------------------------------

interface ScreenTransitionProps {
  /** A key that changes when the screen changes (e.g., the wizard step name) */
  transitionKey: string;
  /** The content to render inside the transition wrapper */
  children: ReactNode;
  /** Duration of the transition in ms (default: 300) */
  duration?: number;
  /** Additional className */
  className?: string;
}

/**
 * Wraps wizard screen content and applies a CSS fade+slide transition
 * whenever the `transitionKey` changes.
 *
 * Animation flow:
 * 1. On key change → instantly set opacity=0, translateY=12px (exit state)
 * 2. After one frame → render new content + animate to opacity=1, translateY=0
 *
 * This creates a smooth "content slides up and fades in" effect without
 * any jarring layout shifts.
 */
export function ScreenTransition({
  transitionKey,
  children,
  duration = 300,
  className = "",
}: ScreenTransitionProps) {
  const [visible, setVisible] = useState(false);
  const [displayedKey, setDisplayedKey] = useState(transitionKey);
  const [content, setContent] = useState<ReactNode>(children);
  const isFirstRender = useRef(true);

  useEffect(() => {
    if (isFirstRender.current) {
      // First render: fade in immediately
      isFirstRender.current = false;
      requestAnimationFrame(() => {
        setVisible(true);
      });
      return;
    }

    if (transitionKey !== displayedKey) {
      // Key changed: fade out, swap content, then fade in
      setVisible(false);

      const timer = setTimeout(() => {
        setContent(children);
        setDisplayedKey(transitionKey);
        // Wait one frame for the DOM to update, then fade in
        requestAnimationFrame(() => {
          setVisible(true);
        });
      }, duration);

      return () => clearTimeout(timer);
    }
  }, [transitionKey, displayedKey, duration, children]);

  // Update content when children change within the same step
  useEffect(() => {
    if (transitionKey === displayedKey) {
      setContent(children);
    }
  }, [children, transitionKey, displayedKey]);

  return (
    <div
      className={`screen-transition ${className}`}
      style={{
        opacity: visible ? 1 : 0,
        transform: visible ? "translateY(0)" : "translateY(12px)",
        transition: `opacity ${duration}ms ease-out, transform ${duration}ms ease-out`,
        willChange: "opacity, transform",
      }}
    >
      {content}
    </div>
  );
}
