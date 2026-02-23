import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

// ---------------------------------------------------------------------------
// Layout Variants
// ---------------------------------------------------------------------------

/** Layout background variants matching the app specification. */
export type LayoutVariant = "gradient" | "neutral" | "dark";

interface LayoutProps {
  /** Background variant: "gradient" (indigo->purple hero), "neutral" (light bg), "dark" (dark bg) */
  variant?: LayoutVariant;
  /** Center content vertically and horizontally (single card screens) */
  centered?: boolean;
  /** Additional className overrides */
  className?: string;
  /** Child content */
  children: ReactNode;
  /** Footer text (e.g., "Powered by SuperMVP.space") */
  footer?: string;
}

/**
 * Base layout wrapper for all screens.
 *
 * Provides:
 * - Gradient background (indigo-50 -> purple/accent) for hero/input screens
 * - Neutral background for form/question screens
 * - Full viewport height with optional centering
 * - Responsive horizontal padding
 * - Optional footer
 */
export function Layout({
  variant = "gradient",
  centered = false,
  className,
  children,
  footer,
}: LayoutProps) {
  const bgClass: Record<LayoutVariant, string> = {
    gradient: "bg-gradient-to-br from-primary-600 via-primary-500 to-accent-600",
    neutral: "bg-neutral-50",
    dark: "bg-neutral-900",
  };

  return (
    <div
      className={cn(
        "min-h-screen w-full",
        bgClass[variant],
        centered && "flex items-center justify-center",
        className
      )}
    >
      {centered ? (
        <div className="w-full max-w-2xl mx-auto px-4 sm:px-6 py-8">
          {children}
          {footer && (
            <p className={cn(
              "text-xs text-center mt-6",
              variant === "gradient" ? "text-white/60" : "text-neutral-400"
            )}>
              {footer}
            </p>
          )}
        </div>
      ) : (
        <div className="w-full">
          {children}
          {footer && (
            <p className={cn(
              "text-xs text-center py-6",
              variant === "gradient" ? "text-white/60" : "text-neutral-400"
            )}>
              {footer}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
