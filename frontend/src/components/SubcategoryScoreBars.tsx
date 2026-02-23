import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { Card } from "./Card";
import type { ScoreCategory } from "../types";

// ---------------------------------------------------------------------------
// Color helpers (same logic as IdeaScoreCard: green >=70, yellow >=40, red <40)
// ---------------------------------------------------------------------------

function getBarColor(score: number): {
  bg: string;
  fill: string;
  text: string;
  textHex: string;
} {
  if (score >= 70) {
    return {
      bg: "bg-success-100",
      fill: "bg-success-500",
      text: "text-success-600",
      textHex: "#16a34a",
    };
  }
  if (score >= 40) {
    return {
      bg: "bg-warning-100",
      fill: "bg-warning-500",
      text: "text-warning-600",
      textHex: "#ca8a04",
    };
  }
  return {
    bg: "bg-danger-100",
    fill: "bg-danger-500",
    text: "text-danger-600",
    textHex: "#dc2626",
  };
}

// ---------------------------------------------------------------------------
// Single Subcategory Bar
// ---------------------------------------------------------------------------

interface SubcategoryBarProps {
  category: ScoreCategory;
  /** Delay before animation starts (ms) — for staggered entrance. */
  delay?: number;
}

function SubcategoryBar({ category, delay = 0 }: SubcategoryBarProps) {
  const color = getBarColor(category.score);
  const [width, setWidth] = useState(0);

  useEffect(() => {
    const timer = setTimeout(() => {
      setWidth(category.score);
    }, delay);
    return () => clearTimeout(timer);
  }, [category.score, delay]);

  return (
    <div className="space-y-1.5" data-testid={`subcategory-bar-${category.name}`}>
      {/* Label row: category name + score value */}
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-neutral-700 truncate mr-2">
          {category.name}
        </span>
        <span
          className={cn("text-sm font-bold tabular-nums shrink-0", color.text)}
          style={{ color: color.textHex }}
        >
          {category.score}
        </span>
      </div>

      {/* Progress bar */}
      <div className={cn("h-2.5 rounded-full overflow-hidden", color.bg)}>
        <div
          className={cn(
            "h-full rounded-full transition-all duration-1000 ease-out",
            color.fill
          )}
          style={{ width: `${width}%` }}
          role="progressbar"
          aria-valuenow={category.score}
          aria-valuemin={0}
          aria-valuemax={100}
        />
      </div>

      {/* Comment text */}
      {category.comment && (
        <p className="text-xs text-neutral-400 leading-snug">
          {category.comment}
        </p>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// SubcategoryScoreBars Component
// ---------------------------------------------------------------------------

interface SubcategoryScoreBarsProps {
  /** Array of 5 subcategory scores from the scorer. */
  categories: ScoreCategory[];
  /** Additional CSS class names. */
  className?: string;
}

/**
 * Displays 5 subcategory scores as horizontal progress bars.
 *
 * Each bar shows:
 * - Category name (left) and score value (right)
 * - Colored progress bar: green >=70, yellow >=40, red <40
 * - Brief comment text below the bar
 *
 * Designed to sit to the right of the circular score card on the report dashboard.
 */
export function SubcategoryScoreBars({
  categories,
  className,
}: SubcategoryScoreBarsProps) {
  if (!categories || categories.length === 0) {
    return null;
  }

  return (
    <Card
      padding="md"
      className={cn("flex flex-col justify-center", className)}
      data-testid="subcategory-score-bars"
    >
      <h3 className="text-base font-bold text-neutral-900 mb-4">
        Оценка по категориям
      </h3>
      <div className="space-y-4">
        {categories.map((cat, idx) => (
          <SubcategoryBar
            key={cat.name}
            category={cat}
            delay={100 + idx * 150}
          />
        ))}
      </div>
    </Card>
  );
}
