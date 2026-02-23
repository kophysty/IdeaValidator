import { AlertTriangle } from "lucide-react";
import { Card, CardHeader } from "./Card";

// ---------------------------------------------------------------------------
// RisksCard Component
// ---------------------------------------------------------------------------

interface RisksCardProps {
  /** List of 2-3 identified risks from IdeaScore.risks */
  risks: string[];
  /** Additional CSS class names */
  className?: string;
}

/**
 * "Ключевые риски" card for the Report Dashboard (Screen 4).
 *
 * Displays identified risks as a bullet list with warning/amber accent styling.
 * Each risk has an AlertTriangle warning icon marker.
 * Positioned on the right side of a two-column layout alongside Recommendations.
 */
export function RisksCard({ risks, className }: RisksCardProps) {
  if (!risks || risks.length === 0) {
    return null;
  }

  return (
    <Card
      variant="warning"
      padding="md"
      className={className}
      data-testid="risks-card"
    >
      <CardHeader
        icon={<AlertTriangle className="w-6 h-6 text-warning-500" />}
        title="Ключевые риски"
        subtitle={`${risks.length} ${risks.length === 1 ? "риск" : risks.length < 5 ? "риска" : "рисков"}`}
      />

      <ul className="mt-4 space-y-3" data-testid="risks-list">
        {risks.map((risk, index) => (
          <li
            key={index}
            className="flex items-start gap-3 text-sm text-neutral-700 leading-relaxed"
          >
            <AlertTriangle className="mt-0.5 shrink-0 w-4 h-4 text-warning-500" />
            <span>{risk}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}
