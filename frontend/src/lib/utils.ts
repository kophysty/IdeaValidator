import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

// ---------------------------------------------------------------------------
// Score Color Coding System
// ---------------------------------------------------------------------------
// Consistent color coding for all score displays:
//   green  — score >= 70 (good)
//   yellow — score >= 40 (moderate)
//   red    — score <  40 (poor)
// ---------------------------------------------------------------------------

export interface ScoreColorConfig {
  /** Hex color for SVG/Recharts fills */
  hex: string;
  /** Tailwind text color class (e.g. "text-success-500") */
  textClass: string;
  /** Hex color for inline text style fallback */
  textHex: string;
  /** Tailwind light background class for badges/labels (e.g. "bg-success-50") */
  bgClass: string;
  /** Tailwind medium background class for progress bar fills (e.g. "bg-success-500") */
  fillClass: string;
  /** Tailwind light background class for progress bar tracks (e.g. "bg-success-100") */
  trackClass: string;
  /** Russian label describing the score quality */
  label: string;
}

/**
 * Returns a consistent color config based on the score value.
 *
 * - Green  for score >= 70 (good potential)
 * - Yellow for score >= 40 (needs improvement)
 * - Red    for score <  40 (high risk)
 */
export function getScoreColor(score: number): ScoreColorConfig {
  if (score >= 70) {
    return {
      hex: "#22c55e",
      textClass: "text-success-500",
      textHex: "#16a34a",
      bgClass: "bg-success-50",
      fillClass: "bg-success-500",
      trackClass: "bg-success-100",
      label: "Отличный потенциал",
    };
  }
  if (score >= 40) {
    return {
      hex: "#eab308",
      textClass: "text-warning-500",
      textHex: "#ca8a04",
      bgClass: "bg-warning-50",
      fillClass: "bg-warning-500",
      trackClass: "bg-warning-100",
      label: "Требует доработки",
    };
  }
  return {
    hex: "#ef4444",
    textClass: "text-danger-500",
    textHex: "#dc2626",
    bgClass: "bg-danger-50",
    fillClass: "bg-danger-500",
    trackClass: "bg-danger-100",
    label: "Высокий риск",
  };
}
