import type { ReactNode, HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

// ---------------------------------------------------------------------------
// Heading Component
// ---------------------------------------------------------------------------

type HeadingLevel = 1 | 2 | 3 | 4;

interface HeadingProps extends HTMLAttributes<HTMLHeadingElement> {
  /** Heading level (1-4) */
  level?: HeadingLevel;
  /** Child content */
  children: ReactNode;
  /** Additional className */
  className?: string;
}

const headingStyles: Record<HeadingLevel, string> = {
  1: "text-3xl sm:text-4xl font-bold tracking-tight text-neutral-900",
  2: "text-2xl sm:text-3xl font-bold tracking-tight text-neutral-900",
  3: "text-lg sm:text-xl font-bold text-neutral-900",
  4: "text-base font-bold text-neutral-900",
};

/**
 * Consistent heading component with responsive typography scales.
 *
 * Sizes (mobile → desktop):
 * - h1: 30px → 36px (page titles)
 * - h2: 24px → 30px (section titles)
 * - h3: 18px → 20px (card titles)
 * - h4: 16px (sub-headings)
 */
export function Heading({ level = 1, children, className, ...props }: HeadingProps) {
  const Tag = `h${level}` as const;
  return (
    <Tag className={cn(headingStyles[level], className)} {...props}>
      {children}
    </Tag>
  );
}

// ---------------------------------------------------------------------------
// Text Component
// ---------------------------------------------------------------------------

type TextVariant = "body" | "small" | "muted" | "caption";

interface TextProps extends HTMLAttributes<HTMLParagraphElement> {
  /** Text style variant */
  variant?: TextVariant;
  /** Override HTML element (defaults to p) */
  as?: "p" | "span" | "div";
  /** Child content */
  children: ReactNode;
  /** Additional className */
  className?: string;
}

const textStyles: Record<TextVariant, string> = {
  body: "text-base text-neutral-700 leading-relaxed",
  small: "text-sm text-neutral-600",
  muted: "text-sm text-neutral-500",
  caption: "text-xs text-neutral-400",
};

/**
 * Consistent text component with semantic variants.
 *
 * - body: Standard paragraph text (16px, neutral-700)
 * - small: Secondary text (14px, neutral-600)
 * - muted: Tertiary text (14px, neutral-500)
 * - caption: Fine print (12px, neutral-400)
 */
export function Text({ variant = "body", as: Tag = "p", children, className, ...props }: TextProps) {
  return (
    <Tag className={cn(textStyles[variant], className)} {...props}>
      {children}
    </Tag>
  );
}

// ---------------------------------------------------------------------------
// Badge Component
// ---------------------------------------------------------------------------

type BadgeColor = "primary" | "accent" | "success" | "warning" | "danger" | "neutral";

interface BadgeProps {
  /** Color scheme */
  color?: BadgeColor;
  /** Badge text */
  children: ReactNode;
  /** Additional className */
  className?: string;
}

const badgeStyles: Record<BadgeColor, string> = {
  primary: "bg-primary-50 text-primary-700",
  accent: "bg-accent-400/10 text-accent-700",
  success: "bg-success-50 text-success-700",
  warning: "bg-warning-50 text-warning-700",
  danger: "bg-danger-50 text-danger-700",
  neutral: "bg-neutral-100 text-neutral-700",
};

/**
 * Inline badge/tag for categorization and context display.
 */
export function Badge({ color = "primary", children, className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-3 py-1 text-xs font-medium",
        badgeStyles[color],
        className
      )}
    >
      {children}
    </span>
  );
}
