import { Sparkles } from "lucide-react";
import { Card } from "./Card";

// ---------------------------------------------------------------------------
// StartupWisdomCard Component
// ---------------------------------------------------------------------------

interface StartupWisdomCardProps {
  /** AI-generated startup joke/metaphor from IdeaScore.startup_wisdom */
  wisdom: string;
  /** Additional CSS class names */
  className?: string;
}

/**
 * "Startup Wisdom" card for the Report Dashboard (Screen 4).
 *
 * Displays the AI-generated startup joke or metaphor at the bottom
 * of the report. Light purple/indigo background with a Sparkles icon.
 * Uses italic typography to visually distinguish from data sections.
 * Friendly, ironic, positive tone.
 */
export function StartupWisdomCard({ wisdom, className }: StartupWisdomCardProps) {
  if (!wisdom) {
    return null;
  }

  return (
    <Card
      variant="default"
      padding="md"
      className={`bg-gradient-to-br from-primary-50 via-white to-purple-50 border-primary-200 ${className ?? ""}`}
      data-testid="startup-wisdom-card"
    >
      <div className="flex items-start gap-4">
        {/* Icon */}
        <div className="shrink-0 flex items-center justify-center w-10 h-10 rounded-xl bg-primary-100">
          <Sparkles className="w-5 h-5 text-primary-500" />
        </div>

        {/* Content */}
        <div className="min-w-0 flex-1">
          <h3 className="font-semibold text-primary-700 text-sm uppercase tracking-wide mb-2">
            Мудрость стартапера
          </h3>
          <p
            className="text-neutral-700 text-base leading-relaxed italic"
            data-testid="startup-wisdom-text"
          >
            &ldquo;{wisdom}&rdquo;
          </p>
        </div>
      </div>
    </Card>
  );
}
