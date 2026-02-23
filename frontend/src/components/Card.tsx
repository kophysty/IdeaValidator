import type { ReactNode, HTMLAttributes } from "react";
import { cn } from "@/lib/utils";

// ---------------------------------------------------------------------------
// Card Component
// ---------------------------------------------------------------------------

/** Visual emphasis level for cards. */
export type CardVariant = "default" | "highlight" | "success" | "danger" | "warning";

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  /** Visual variant */
  variant?: CardVariant;
  /** Padding size preset */
  padding?: "sm" | "md" | "lg";
  /** Child content */
  children: ReactNode;
  /** Additional className overrides */
  className?: string;
}

/**
 * Reusable card component matching the design system.
 *
 * Base style: white background, border, rounded-2xl, soft shadow.
 * Variants add colored borders for different semantic states.
 */
export function Card({
  variant = "default",
  padding = "md",
  children,
  className,
  ...props
}: CardProps) {
  const variantClasses: Record<CardVariant, string> = {
    default: "border-neutral-200",
    highlight: "border-primary-300 ring-2 ring-primary-100",
    success: "border-success-300",
    danger: "border-danger-300",
    warning: "border-warning-300",
  };

  const paddingClasses = {
    sm: "p-4",
    md: "p-6",
    lg: "p-8",
  };

  return (
    <div
      className={cn(
        "bg-white rounded-2xl shadow-sm border transition-all",
        variantClasses[variant],
        paddingClasses[padding],
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

// ---------------------------------------------------------------------------
// CardHeader — optional header section within a Card
// ---------------------------------------------------------------------------

interface CardHeaderProps {
  /** Icon element (Lucide icon or emoji) */
  icon?: ReactNode;
  /** Title text */
  title: string;
  /** Optional subtitle/description */
  subtitle?: string;
  /** Additional className */
  className?: string;
}

/**
 * Card header with optional icon, title, and subtitle.
 */
export function CardHeader({ icon, title, subtitle, className }: CardHeaderProps) {
  return (
    <div className={cn("flex items-start gap-3", className)}>
      {icon && <span className="text-2xl shrink-0 mt-0.5">{icon}</span>}
      <div className="min-w-0">
        <h3 className="font-bold text-neutral-900 text-base">{title}</h3>
        {subtitle && (
          <p className="text-sm text-neutral-500 mt-0.5">{subtitle}</p>
        )}
      </div>
    </div>
  );
}
