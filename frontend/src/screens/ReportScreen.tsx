import { RefreshCw } from "lucide-react";
import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
} from "recharts";
import type { FullReport } from "../types";
import { Layout } from "../components/Layout";
import { Card } from "../components/Card";
import { IdeaScoreCard } from "../components/IdeaScoreCard";
import { PainPointsCard } from "../components/PainPointsCard";
import { RecommendationsCard } from "../components/RecommendationsCard";
import { RisksCard } from "../components/RisksCard";
import { CompetitorOpportunityCard } from "../components/CompetitorOpportunityCard";
import { MarketSizeCards } from "../components/MarketSizeCards";
import { StartupWisdomCard } from "../components/StartupWisdomCard";
import { Heading, Text } from "../components/Typography";
import { Button } from "../components/Button";

interface ReportScreenProps {
  ideaText: string;
  report: FullReport;
  onNewAnalysis: () => void;
}

/**
 * Step 4: Report Dashboard Screen
 *
 * Full scrollable dashboard with score, Recharts radar chart,
 * recommendations, competitors, market data, user voice sections.
 */
export function ReportScreen({
  ideaText,
  report,
  onNewAnalysis,
}: ReportScreenProps) {
  const { scorer } = report;

  // Build radar chart data from score categories
  const radarData = scorer.categories.map((cat) => ({
    subject: cat.name,
    score: cat.score,
    fullMark: 100,
  }));

  return (
    <Layout variant="neutral" footer="Powered by SuperMVP.space — AI-first MVP разработка">
      <div data-testid="screen-report" className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="min-w-0">
            <Heading level={1}>Отчёт валидации</Heading>
            <Text variant="muted" className="mt-1 truncate max-w-lg">
              {ideaText}
            </Text>
          </div>
          <Button
            variant="primary"
            size="md"
            icon={<RefreshCw className="w-4 h-4" />}
            onClick={onNewAnalysis}
          >
            Новый анализ
          </Button>
        </div>

        {/* Score + Radar Chart */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Overall Score — Circular Progress Bar */}
          <IdeaScoreCard score={scorer.total} />

          {/* Radar Chart (Recharts) */}
          <Card padding="md">
            <Text variant="muted" className="text-center mb-2">
              Оценка по категориям
            </Text>
            {radarData.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke="#e2e8f0" />
                  <PolarAngleAxis
                    dataKey="subject"
                    tick={{ fontSize: 12, fill: "#64748b" }}
                  />
                  <PolarRadiusAxis
                    angle={30}
                    domain={[0, 100]}
                    tick={{ fontSize: 10, fill: "#94a3b8" }}
                  />
                  <Radar
                    name="Score"
                    dataKey="score"
                    stroke="#6366f1"
                    fill="#6366f1"
                    fillOpacity={0.3}
                  />
                </RadarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[250px] flex items-center justify-center">
                <Text variant="muted">Нет данных для графика</Text>
              </div>
            )}
          </Card>
        </div>

        {/* Pain Points — User Voice */}
        {report.user_voice?.pain_points && report.user_voice.pain_points.length > 0 && (
          <PainPointsCard painPoints={report.user_voice.pain_points} />
        )}

        {/* Recommendations + Risks — Two-column row */}
        {((scorer.recommendations && scorer.recommendations.length > 0) ||
          (scorer.risks && scorer.risks.length > 0)) && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <RecommendationsCard recommendations={scorer.recommendations} />
            <RisksCard risks={scorer.risks} />
          </div>
        )}

        {/* Competitor Opportunity Card */}
        {report.competitor_scout?.opportunity && (
          <CompetitorOpportunityCard
            opportunity={report.competitor_scout.opportunity}
          />
        )}

        {/* Market Size — TAM / SAM / SOM */}
        {report.market_analyst && (
          <MarketSizeCards
            tam={report.market_analyst.tam}
            sam={report.market_analyst.sam}
            som={report.market_analyst.som}
          />
        )}

        {/* Startup Wisdom — AI-generated joke/metaphor */}
        {scorer.startup_wisdom && (
          <StartupWisdomCard wisdom={scorer.startup_wisdom} />
        )}
      </div>
    </Layout>
  );
}
