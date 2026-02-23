import { Lightbulb } from "lucide-react";
import { Card, CardHeader } from "./Card";

// ---------------------------------------------------------------------------
// RecommendationsCard Component
// ---------------------------------------------------------------------------

interface RecommendationsCardProps {
  /** List of 3 actionable recommendations from IdeaScore.recommendations */
  recommendations: string[];
  /** Additional CSS class names */
  className?: string;
}

/**
 * "Следующие шаги" card for the Report Dashboard (Screen 4).
 *
 * Displays 3 numbered actionable recommendations derived from the scorer.
 * Positioned on the left side of a two-column row alongside the Risks card.
 */
export function RecommendationsCard({
  recommendations,
  className,
}: RecommendationsCardProps) {
  if (!recommendations || recommendations.length === 0) {
    return null;
  }

  return (
    <Card
      variant="success"
      padding="md"
      className={className}
      data-testid="recommendations-card"
    >
      <CardHeader
        icon={<Lightbulb className="w-6 h-6 text-success-600" />}
        title="Следующие шаги"
        subtitle={`${recommendations.length} рекомендаций`}
      />

      <ol className="mt-4 space-y-3" data-testid="recommendations-list">
        {recommendations.map((rec, index) => (
          <li
            key={index}
            className="flex items-start gap-3 text-sm text-neutral-700 leading-relaxed"
          >
            <span className="mt-0.5 shrink-0 flex items-center justify-center w-6 h-6 rounded-full bg-success-100 text-success-700 font-semibold text-xs">
              {index + 1}
            </span>
            <span>{rec}</span>
          </li>
        ))}
      </ol>
    </Card>
  );
}
