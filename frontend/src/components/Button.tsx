import type { ReactNode, ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

// ---------------------------------------------------------------------------
// Button Component
// ---------------------------------------------------------------------------

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md" | "lg";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /** Visual variant */
  variant?: ButtonVariant;
  /** Size preset */
  size?: ButtonSize;
  /** Show loading state */
  loading?: boolean;
  /** Full width */
  fullWidth?: boolean;
  /** Icon before text */
  icon?: ReactNode;
  /** Child content */
  children: ReactNode;
}

const variantStyles: Record<ButtonVariant, string> = {
  primary:
    "bg-primary-600 hover:bg-primary-700 text-white focus:ring-primary-500/30",
  secondary:
    "bg-neutral-100 hover:bg-neutral-200 text-neutral-700 focus:ring-neutral-500/30",
  ghost:
    "bg-transparent hover:bg-neutral-100 text-neutral-600 focus:ring-neutral-500/30",
  danger:
    "bg-danger-600 hover:bg-danger-700 text-white focus:ring-danger-500/30",
};

const sizeStyles: Record<ButtonSize, string> = {
  sm: "py-2 px-4 text-sm rounded-lg",
  md: "py-3 px-6 text-base rounded-xl",
  lg: "py-4 px-8 text-lg rounded-xl",
};

/**
 * Consistent button component.
 *
 * Features:
 * - Multiple variants (primary, secondary, ghost, danger)
 * - 3 size presets (sm, md, lg) with proper rounded corners
 * - Loading state with spinner
 * - Optional leading icon
 * - Full width mode
 * - Disabled state with reduced opacity
 */
export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  fullWidth = false,
  icon,
  children,
  className,
  disabled,
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(
        "font-medium transition-colors cursor-pointer",
        "focus:outline-none focus:ring-2",
        "disabled:opacity-50 disabled:cursor-not-allowed",
        "inline-flex items-center justify-center gap-2",
        variantStyles[variant],
        sizeStyles[size],
        fullWidth && "w-full",
        className
      )}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? (
        <svg
          className="animate-spin h-4 w-4"
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
        >
          <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="4"
          />
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
          />
        </svg>
      ) : icon ? (
        <span className="shrink-0">{icon}</span>
      ) : null}
      {children}
    </button>
  );
}
