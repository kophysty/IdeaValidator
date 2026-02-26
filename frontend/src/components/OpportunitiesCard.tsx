import { TrendingUp } from "lucide-react";
import { Card, CardHeader } from "./Card";

// ---------------------------------------------------------------------------
// OpportunitiesCard Component
// ---------------------------------------------------------------------------

interface OpportunitiesCardProps {
  /** List of 2-3 opportunities from UserVoiceData.opportunities */
  opportunities: string[];
  /** Additional CSS class names */
  className?: string;
}

/**
 * "Возможности" card for the Report Dashboard (Screen 4).
 *
 * Displays opportunities as a bullet list with green accent styling.
 * Each opportunity has a green circle bullet marker icon.
 * Visual contrast with PainPointsCard (green vs red).
 */
export function OpportunitiesCard({ opportunities, className }: OpportunitiesCardProps) {
  if (!opportunities || opportunities.length === 0) {
    return null;
  }

  return (
    <Card
      variant="success"
      padding="md"
      className={className}
      data-testid="opportunities-card"
    >
      <CardHeader
        icon={<TrendingUp className="w-6 h-6 text-success-500" />}
        title="Возможности"
        subtitle={`${opportunities.length} ключевых возможностей`}
      />

      <ul className="mt-4 space-y-3" data-testid="opportunities-list">
        {opportunities.map((opportunity, index) => (
          <li
            key={index}
            className="flex items-start gap-3 text-sm text-neutral-700 leading-relaxed"
          >
            <span className="mt-1.5 shrink-0 w-2 h-2 rounded-full bg-success-400" />
            <span>{opportunity}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}
