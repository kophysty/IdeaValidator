import { TrendingUp, BarChart3, ExternalLink } from "lucide-react";
import { Card } from "./Card";
import { Text, Badge } from "./Typography";

// ---------------------------------------------------------------------------
// MarketDetailCards Component — CAGR + Market Stage (below TAM/SAM/SOM)
// ---------------------------------------------------------------------------

/** Market stage values returned by the backend. */
type MarketStage = "growing" | "emerging" | "mature";

interface MarketDetailCardsProps {
  /** Compound Annual Growth Rate (e.g., '12.5%'). */
  cagr: string;
  /** Current market stage: growing, emerging, or mature. */
  stage: MarketStage;
  /** Source URLs used for market data (up to 5). */
  sources: string[];
  /** Additional CSS class names */
  className?: string;
}

/** Map backend stage values to Russian labels. */
const stageLabels: Record<MarketStage, string> = {
  growing: "Растущий",
  emerging: "Формирующийся",
  mature: "Зрелый",
};

/** Map stage values to badge colors for semantic meaning. */
const stageBadgeColors: Record<MarketStage, "success" | "accent" | "warning"> = {
  growing: "success",
  emerging: "accent",
  mature: "warning",
};

/** Map stage values to descriptive text. */
const stageDescriptions: Record<MarketStage, string> = {
  growing: "Рынок активно растёт, высокий потенциал для новых игроков",
  emerging: "Рынок только формируется, есть возможность занять нишу",
  mature: "Зрелый рынок с устоявшимися игроками, высокая конкуренция",
};

/**
 * Two cards in a row below TAM/SAM/SOM:
 * - CAGR card with trend icon and percentage
 * - Market Stage card with badge (Растущий / Формирующийся / Зрелый)
 *
 * Includes data sources in small muted text below the cards.
 */
export function MarketDetailCards({
  cagr,
  stage,
  sources,
  className,
}: MarketDetailCardsProps) {
  const stageLabel = stageLabels[stage] ?? stage;
  const badgeColor = stageBadgeColors[stage] ?? "neutral";
  const stageDescription = stageDescriptions[stage] ?? "";

  return (
    <div className={className} data-testid="market-detail-cards">
      {/* Two-column grid for CAGR + Market Stage */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* CAGR Card */}
        <Card padding="md" data-testid="cagr-card">
          <div className="flex flex-col items-center text-center space-y-3">
            {/* Icon */}
            <div className="w-12 h-12 rounded-xl flex items-center justify-center bg-primary-50">
              <TrendingUp className="w-6 h-6 text-primary-600" />
            </div>

            {/* Label */}
            <Text variant="muted" className="font-semibold uppercase tracking-wider text-xs">
              CAGR
            </Text>

            {/* Large percentage figure */}
            <p
              className="text-3xl sm:text-4xl font-bold text-neutral-900 tabular-nums leading-tight"
              data-testid="cagr-value"
            >
              {cagr}
            </p>

            {/* Description */}
            <Text variant="muted" className="text-xs leading-snug">
              Среднегодовой темп роста
            </Text>
          </div>
        </Card>

        {/* Market Stage Card */}
        <Card padding="md" data-testid="market-stage-card">
          <div className="flex flex-col items-center text-center space-y-3">
            {/* Icon */}
            <div className="w-12 h-12 rounded-xl flex items-center justify-center bg-accent-400/10">
              <BarChart3 className="w-6 h-6 text-accent-600" />
            </div>

            {/* Label */}
            <Text variant="muted" className="font-semibold uppercase tracking-wider text-xs">
              Стадия рынка
            </Text>

            {/* Badge with stage label */}
            <div data-testid="market-stage-badge">
              <Badge color={badgeColor} className="text-base px-4 py-1.5 font-semibold">
                {stageLabel}
              </Badge>
            </div>

            {/* Description */}
            <Text variant="muted" className="text-xs leading-snug">
              {stageDescription}
            </Text>
          </div>
        </Card>
      </div>

      {/* Data Sources */}
      {sources && sources.length > 0 && (
        <div className="mt-3 px-1" data-testid="market-sources">
          <Text variant="caption" className="flex items-center gap-1 mb-1">
            <ExternalLink className="w-3 h-3 inline-block" />
            Источники данных:
          </Text>
          <div className="flex flex-wrap gap-x-3 gap-y-1">
            {sources.map((source, idx) => (
              <a
                key={idx}
                href={source}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-neutral-400 hover:text-primary-600 truncate max-w-[250px] transition-colors"
                title={source}
              >
                {new URL(source).hostname.replace("www.", "")}
              </a>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
