import { Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

// ---------------------------------------------------------------------------
// CompetitorOpportunityCard Component
// ---------------------------------------------------------------------------

interface CompetitorOpportunityCardProps {
  /** Opportunity text from CompetitorAnalysis.opportunity */
  opportunity: string;
  /** Additional CSS class names */
  className?: string;
}

/**
 * "Ваша возможность" accent card for the Report Dashboard (Screen 4).
 *
 * Displayed at the top of the competitor analysis section.
 * Uses a gradient background (indigo -> purple) to stand out and
 * highlight where the startup idea can win against competitors.
 */
export function CompetitorOpportunityCard({
  opportunity,
  className,
}: CompetitorOpportunityCardProps) {
  if (!opportunity) {
    return null;
  }

  return (
    <div
      data-testid="competitor-opportunity-card"
      className={cn(
        "relative overflow-hidden rounded-2xl p-6 shadow-lg",
        "bg-gradient-to-r from-primary-600 via-primary-500 to-accent-500",
        className
      )}
    >
      {/* Decorative glow circles */}
      <div className="absolute -top-10 -right-10 w-40 h-40 rounded-full bg-white/10 blur-2xl" />
      <div className="absolute -bottom-8 -left-8 w-32 h-32 rounded-full bg-white/10 blur-2xl" />

      {/* Content */}
      <div className="relative z-10">
        {/* Header */}
        <div className="flex items-center gap-3 mb-3">
          <span className="flex items-center justify-center w-10 h-10 rounded-xl bg-white/20 backdrop-blur-sm">
            <Sparkles className="w-5 h-5 text-white" />
          </span>
          <h3 className="text-lg font-bold text-white tracking-tight">
            Ваша возможность
          </h3>
        </div>

        {/* Opportunity text */}
        <p
          className="text-white/90 text-base leading-relaxed"
          data-testid="opportunity-text"
        >
          {opportunity}
        </p>
      </div>
    </div>
  );
}
