import { TrendingUp, Target, Crosshair } from "lucide-react";
import type { ReactNode } from "react";
import { Card } from "./Card";
import { Text } from "./Typography";

// ---------------------------------------------------------------------------
// MarketSizeCards Component
// ---------------------------------------------------------------------------

interface MarketSizeCardsProps {
  /** Total Addressable Market (e.g., '$4.7B') */
  tam: string;
  /** Serviceable Addressable Market (e.g., '$840M') */
  sam: string;
  /** Serviceable Obtainable Market (e.g., '$50M') */
  som: string;
  /** Additional CSS class names */
  className?: string;
}

/** A single market size metric card. */
function MarketMetricCard({
  icon,
  label,
  value,
  description,
  accentColor,
  testId,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  description: string;
  accentColor: string;
  testId: string;
}) {
  return (
    <Card padding="md" data-testid={testId}>
      <div className="flex flex-col items-center text-center space-y-3">
        {/* Icon */}
        <div
          className={`w-12 h-12 rounded-xl flex items-center justify-center ${accentColor}`}
        >
          {icon}
        </div>

        {/* Label (TAM / SAM / SOM) */}
        <Text variant="muted" className="font-semibold uppercase tracking-wider text-xs">
          {label}
        </Text>

        {/* Large figure */}
        <p
          className="text-3xl sm:text-4xl font-bold text-neutral-900 tabular-nums leading-tight"
          data-testid={`${testId}-value`}
        >
          {value}
        </p>

        {/* Descriptive label */}
        <Text variant="muted" className="text-xs leading-snug">
          {description}
        </Text>
      </div>
    </Card>
  );
}

/**
 * Three market size cards in a row: TAM, SAM, SOM.
 *
 * Each card displays a large monetary figure with an icon,
 * an abbreviation label, and a descriptive subtitle.
 * Uses a responsive 3-column grid (stacks on mobile).
 */
export function MarketSizeCards({ tam, sam, som, className }: MarketSizeCardsProps) {
  return (
    <div
      className={`grid grid-cols-1 sm:grid-cols-3 gap-4 ${className ?? ""}`}
      data-testid="market-size-cards"
    >
      <MarketMetricCard
        icon={<TrendingUp className="w-6 h-6 text-primary-600" />}
        label="TAM"
        value={tam}
        description="Total Addressable Market"
        accentColor="bg-primary-50"
        testId="tam-card"
      />
      <MarketMetricCard
        icon={<Target className="w-6 h-6 text-accent-600" />}
        label="SAM"
        value={sam}
        description="Serviceable Addressable Market"
        accentColor="bg-accent-400/10"
        testId="sam-card"
      />
      <MarketMetricCard
        icon={<Crosshair className="w-6 h-6 text-success-600" />}
        label="SOM"
        value={som}
        description="Serviceable Obtainable Market"
        accentColor="bg-success-50"
        testId="som-card"
      />
    </div>
  );
}
