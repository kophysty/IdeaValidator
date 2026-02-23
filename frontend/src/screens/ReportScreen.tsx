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
  const scoreColor =
    scorer.total >= 70
      ? "text-success-500"
      : scorer.total >= 40
        ? "text-warning-500"
        : "text-danger-500";

  // Build radar chart data from score categories
  const radarData = scorer.categories.map((cat) => ({
    subject: cat.name,
    score: cat.score,
    fullMark: 100,
  }));

  return (
    <Layout variant="neutral">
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
          {/* Overall Score */}
          <Card padding="lg" className="flex flex-col items-center justify-center">
            <span className={`text-7xl font-bold ${scoreColor}`}>
              {scorer.total}
            </span>
            <Text variant="muted" className="mt-2">
              из 100
            </Text>
          </Card>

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

        {/* Placeholder for full report sections */}
        <Card>
          <Text variant="muted" className="text-center">
            Report dashboard sections will be rendered here
          </Text>
        </Card>

        {/* Footer */}
        <Text variant="caption" className="text-center">
          Powered by SuperMVP.space — AI-first MVP разработка
        </Text>
      </div>
    </Layout>
  );
}
