import { ExternalLink, ThumbsUp, ThumbsDown, DollarSign } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Competitor } from "../types";

// ---------------------------------------------------------------------------
// CompetitorCard Component
// ---------------------------------------------------------------------------

interface CompetitorCardProps {
  /** Competitor data from the CompetitorAnalysis */
  competitor: Competitor;
  /** Additional CSS class names */
  className?: string;
}

/**
 * Individual competitor card for the Report Dashboard (Screen 4).
 *
 * Displays competitor name with clickable URL (opens in new tab),
 * pricing badge, 1-2 sentence description, and two-column layout
 * for strengths (green) and weaknesses (red).
 */
export function CompetitorCard({ competitor, className }: CompetitorCardProps) {
  const { name, url, description, pricing, strengths, weaknesses } = competitor;

  return (
    <div
      data-testid="competitor-card"
      className={cn(
        "bg-white rounded-2xl shadow-sm border border-neutral-200 p-6 transition-all hover:shadow-md",
        className
      )}
    >
      {/* Header: Name + URL + Pricing Badge */}
      <div className="flex flex-col sm:flex-row sm:items-center gap-2 mb-3">
        <div className="flex items-center gap-2 min-w-0 flex-1">
          <h4
            className="text-lg font-bold text-neutral-900 truncate"
            data-testid="competitor-name"
          >
            {name}
          </h4>
          {url && (
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-sm text-primary-600 hover:text-primary-700 hover:underline shrink-0"
              data-testid="competitor-url"
            >
              <ExternalLink className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">сайт</span>
            </a>
          )}
        </div>

        {pricing && (
          <span
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-primary-50 text-primary-700 text-xs font-medium border border-primary-200 shrink-0 w-fit"
            data-testid="competitor-pricing"
          >
            <DollarSign className="w-3 h-3" />
            {pricing}
          </span>
        )}
      </div>

      {/* Description */}
      {description && (
        <p
          className="text-sm text-neutral-600 leading-relaxed mb-4"
          data-testid="competitor-description"
        >
          {description}
        </p>
      )}

      {/* Strengths & Weaknesses — Two-column layout */}
      {((strengths && strengths.length > 0) ||
        (weaknesses && weaknesses.length > 0)) && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {/* Strengths (green) */}
          <div data-testid="competitor-strengths">
            <div className="flex items-center gap-1.5 mb-2">
              <ThumbsUp className="w-4 h-4 text-success-600" />
              <span className="text-sm font-semibold text-success-700">
                Сильные стороны
              </span>
            </div>
            {strengths && strengths.length > 0 ? (
              <ul className="space-y-1">
                {strengths.map((item, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2 text-sm text-neutral-700"
                  >
                    <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-success-500 shrink-0" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-neutral-400 italic">Нет данных</p>
            )}
          </div>

          {/* Weaknesses (red) */}
          <div data-testid="competitor-weaknesses">
            <div className="flex items-center gap-1.5 mb-2">
              <ThumbsDown className="w-4 h-4 text-danger-600" />
              <span className="text-sm font-semibold text-danger-700">
                Слабые стороны
              </span>
            </div>
            {weaknesses && weaknesses.length > 0 ? (
              <ul className="space-y-1">
                {weaknesses.map((item, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2 text-sm text-neutral-700"
                  >
                    <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-danger-500 shrink-0" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-neutral-400 italic">Нет данных</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
