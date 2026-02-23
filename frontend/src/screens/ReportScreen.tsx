import type { ResearchReport } from "../types";

interface ReportScreenProps {
  ideaText: string;
  report: ResearchReport;
  onNewAnalysis: () => void;
}

/**
 * Step 4: Report Dashboard Screen
 *
 * Full scrollable dashboard with score, recommendations, competitors,
 * market data, user voice, and startup wisdom sections.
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

  return (
    <div data-testid="screen-report" className="min-h-screen bg-neutral-50 py-8">
      <div className="max-w-6xl mx-auto px-4 space-y-8">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-neutral-900">
              Отчёт валидации
            </h1>
            <p className="text-neutral-500 mt-1">{ideaText}</p>
          </div>
          <button
            onClick={onNewAnalysis}
            className="bg-primary-600 hover:bg-primary-700 text-white font-medium py-2 px-6 rounded-xl transition-colors cursor-pointer"
          >
            Новый анализ
          </button>
        </div>

        {/* Score */}
        <div className="bg-white rounded-2xl shadow-sm border border-neutral-200 p-8">
          <div className="text-center">
            <span className={`text-6xl font-bold ${scoreColor}`}>
              {scorer.total}
            </span>
            <p className="text-neutral-500 mt-2">из 100</p>
          </div>
        </div>

        {/* Placeholder for full report sections */}
        <div className="bg-white rounded-2xl shadow-sm border border-neutral-200 p-6">
          <p className="text-neutral-400 text-center">
            Report dashboard sections will be rendered here
          </p>
        </div>

        {/* Footer */}
        <p className="text-xs text-neutral-400 text-center">
          Powered by SuperMVP.space — AI-first MVP разработка
        </p>
      </div>
    </div>
  );
}
