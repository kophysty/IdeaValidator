import { AlertCircle } from "lucide-react";
import { Card, CardHeader } from "./Card";

// ---------------------------------------------------------------------------
// PainPointsCard Component
// ---------------------------------------------------------------------------

interface PainPointsCardProps {
  /** List of 3-5 pain points from UserVoiceData.pain_points */
  painPoints: string[];
  /** Additional CSS class names */
  className?: string;
}

/**
 * "Боли пользователей" card for the Report Dashboard (Screen 4).
 *
 * Displays user pain points as a bullet list with red accent styling.
 * Each pain point has a red circle bullet marker icon.
 */
export function PainPointsCard({ painPoints, className }: PainPointsCardProps) {
  if (!painPoints || painPoints.length === 0) {
    return null;
  }

  return (
    <Card
      variant="danger"
      padding="md"
      className={className}
      data-testid="pain-points-card"
    >
      <CardHeader
        icon={<AlertCircle className="w-6 h-6 text-danger-500" />}
        title="Боли пользователей"
        subtitle={`${painPoints.length} ключевых проблем`}
      />

      <ul className="mt-4 space-y-3" data-testid="pain-points-list">
        {painPoints.map((point, index) => (
          <li
            key={index}
            className="flex items-start gap-3 text-sm text-neutral-700 leading-relaxed"
          >
            <span className="mt-1.5 shrink-0 w-2 h-2 rounded-full bg-danger-400" />
            <span>{point}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}
