import { RefreshCw, Swords } from "lucide-react";
import type { FullReport } from "../types";
import { Layout } from "../components/Layout";
import { IdeaScoreCard } from "../components/IdeaScoreCard";
import { SubcategoryScoreBars } from "../components/SubcategoryScoreBars";
import { PainPointsCard } from "../components/PainPointsCard";
import { OpportunitiesCard } from "../components/OpportunitiesCard";
import { RecommendationsCard } from "../components/RecommendationsCard";
import { RisksCard } from "../components/RisksCard";
import { CompetitorOpportunityCard } from "../components/CompetitorOpportunityCard";
import { CompetitorCard } from "../components/CompetitorCard";
import { MarketSizeCards } from "../components/MarketSizeCards";
import { MarketDetailCards } from "../components/MarketDetailCards";
import { StartupWisdomCard } from "../components/StartupWisdomCard";
import { DiscussionsCard } from "../components/DiscussionsCard";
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

  return (
    <Layout variant="neutral" footer="Создано SuperMVP.space — AI-first MVP разработка">
      <div data-testid="screen-report" className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 animate-report-section-enter report-stagger-1">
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

        {/* Score + Subcategory Bars */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 animate-report-section-enter report-stagger-2">
          {/* LEFT: Overall Score — Circular Progress Bar */}
          <IdeaScoreCard score={scorer.total} />

          {/* RIGHT: 5 Subcategory Horizontal Progress Bars */}
          <SubcategoryScoreBars categories={scorer.categories} />
        </div>

        {/* Pain Points & Opportunities — User Voice (red vs green contrast) */}
        {((report.user_voice?.pain_points && report.user_voice.pain_points.length > 0) ||
          (report.user_voice?.opportunities && report.user_voice.opportunities.length > 0)) && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 animate-report-section-enter report-stagger-3">
            {report.user_voice?.pain_points && report.user_voice.pain_points.length > 0 && (
              <PainPointsCard painPoints={report.user_voice.pain_points} />
            )}
            {report.user_voice?.opportunities && report.user_voice.opportunities.length > 0 && (
              <OpportunitiesCard opportunities={report.user_voice.opportunities} />
            )}
          </div>
        )}

        {/* Discussions — Reddit/HN discussion items */}
        {report.user_voice?.items && report.user_voice.items.length > 0 && (
          <div className="animate-report-section-enter report-stagger-4">
            <DiscussionsCard items={report.user_voice.items} />
          </div>
        )}

        {/* Recommendations + Risks — Two-column row */}
        {((scorer.recommendations && scorer.recommendations.length > 0) ||
          (scorer.risks && scorer.risks.length > 0)) && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 animate-report-section-enter report-stagger-5">
            <RecommendationsCard recommendations={scorer.recommendations} />
            <RisksCard risks={scorer.risks} />
          </div>
        )}

        {/* Competitor Opportunity Card */}
        {report.competitor_scout?.opportunity && (
          <div className="animate-report-section-enter report-stagger-6">
            <CompetitorOpportunityCard
              opportunity={report.competitor_scout.opportunity}
            />
          </div>
        )}

        {/* Competitor Cards — 5-8 cards vertically */}
        {report.competitor_scout?.competitors &&
          report.competitor_scout.competitors.length > 0 && (
          <div data-testid="competitor-cards-section" className="animate-report-section-enter report-stagger-7">
            <div className="flex items-center gap-2 mb-4">
              <Swords className="w-5 h-5 text-primary-600" />
              <Heading level={2}>Конкуренты</Heading>
              <Text variant="muted" className="ml-1">
                ({report.competitor_scout.competitors.length})
              </Text>
            </div>
            <div className="space-y-4">
              {report.competitor_scout.competitors.map((competitor, idx) => (
                <CompetitorCard key={idx} competitor={competitor} />
              ))}
            </div>
          </div>
        )}

        {/* Market Size — TAM / SAM / SOM */}
        {report.market_analyst && (
          <div className="animate-report-section-enter report-stagger-8">
            <MarketSizeCards
              tam={report.market_analyst.tam}
              sam={report.market_analyst.sam}
              som={report.market_analyst.som}
            />
          </div>
        )}

        {/* CAGR + Market Stage — below TAM/SAM/SOM */}
        {report.market_analyst && (
          <MarketDetailCards
            cagr={report.market_analyst.cagr}
            stage={report.market_analyst.stage}
            sources={report.market_analyst.sources}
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
