import { useState, useCallback } from "react";
import type {
  WizardStep,
  UserAnswers,
  FullReport,
  AgentName,
  ContextData,
  AnalyzeIdeaResponse,
} from "./types";
import {
  IdeaInputScreen,
  SmartQuestionsScreen,
  ResearchProgressScreen,
  ReportScreen,
} from "./screens";
import type { AgentState } from "./screens";

// ---------------------------------------------------------------------------
// Normalize human-readable answer options to backend-compatible values.
// The analyze-idea endpoint returns friendly labels (e.g. "B2B (бизнесы)")
// but the context fields expect machine values (e.g. "b2b").
// ---------------------------------------------------------------------------
const ANSWER_NORMALIZERS: Record<string, Record<string, string>> = {
  customer_type: {
    "B2B (бизнесы)": "b2b",
    "B2C (потребители)": "b2c",
    "Оба": "both",
    b2b: "b2b",
    b2c: "b2c",
    both: "both",
  },
};

function normalizeAnswer(field: string, value: string): string {
  const normalizer = ANSWER_NORMALIZERS[field];
  return normalizer?.[value] ?? value;
}

// ---------------------------------------------------------------------------
// Default agent states (all pending at start)
// ---------------------------------------------------------------------------

const DEFAULT_AGENT_STATES: Record<AgentName, AgentState> = {
  competitor_scout: { status: "pending", message: "Ожидание..." },
  market_analyst: { status: "pending", message: "Ожидание..." },
  user_voice: { status: "pending", message: "Ожидание..." },
  scorer: { status: "pending", message: "Ожидание..." },
};

// ---------------------------------------------------------------------------
// App Component — Wizard State Machine
// ---------------------------------------------------------------------------

// Temporary test data for report screen footer verification
const TEST_REPORT: FullReport = {
  competitor_scout: { competitors: [], opportunity: "Test", positioning_summary: "Test" },
  market_analyst: { tam: "$1B", sam: "$100M", som: "$10M", stage: "growing", cagr: "15%", sources: [] },
  user_voice: { items: [], pain_points: ["Test pain point"], opportunities: ["Test opportunity"] },
  scorer: {
    total: 72,
    categories: [
      { name: "Рыночный потенциал", score: 80, comment: "Test" },
      { name: "Уровень конкуренции", score: 65, comment: "Test" },
      { name: "Уникальность", score: 75, comment: "Test" },
      { name: "Реализуемость", score: 70, comment: "Test" },
      { name: "Монетизация", score: 68, comment: "Test" },
    ],
    recommendations: ["Test rec 1", "Test rec 2", "Test rec 3"],
    risks: ["Test risk 1", "Test risk 2"],
    startup_wisdom: "Test wisdom",
  },
};

function App() {
  // Current wizard step
  const [step, setStep] = useState<WizardStep>("report");

  // Step 1: User's idea text
  const [ideaText, setIdeaText] = useState<string>("SaaS platform for automated testing");

  // Step 2: Context extracted by LLM + clarifying questions
  const [contextData, setContextData] = useState<{
    context: ContextData;
    summary: string;
    questions: AnalyzeIdeaResponse["questions"];
  } | null>(null);

  // Step 2: User answers to clarifying questions
  const [answers, setAnswers] = useState<UserAnswers>({});

  // Step 3: Per-agent progress
  const [agentStates, setAgentStates] = useState<Record<AgentName, AgentState>>(
    { ...DEFAULT_AGENT_STATES }
  );

  // Step 4: Final research report
  const [researchResults, setResearchResults] = useState<FullReport | null>(
    TEST_REPORT
  );

  // -------------------------------------------------------------------------
  // Transition: Step 1 → Step 2 (goToQuestions)
  // Called after POST /api/analyze-idea returns successfully
  // -------------------------------------------------------------------------
  const goToQuestions = useCallback(
    (response: AnalyzeIdeaResponse) => {
      setContextData({
        context: response.context,
        summary: response.summary,
        questions: response.questions,
      });
      setAnswers({});
      setStep("questions");
    },
    []
  );

  // -------------------------------------------------------------------------
  // Transition: Step 2 → Step 3 (goToResearch)
  // Called when user clicks "Начать анализ" after answering questions.
  // Merges user answers into context data before transitioning.
  // -------------------------------------------------------------------------
  const goToResearch = useCallback(() => {
    // Merge user answers into context data (normalizing values for the backend)
    if (contextData && Object.keys(answers).length > 0) {
      const mergedContext = { ...contextData.context };
      for (const [field, value] of Object.entries(answers)) {
        if (field in mergedContext) {
          (mergedContext as Record<string, unknown>)[field] =
            normalizeAnswer(field, value);
        }
      }
      setContextData((prev) =>
        prev ? { ...prev, context: mergedContext } : prev
      );
    }

    // Reset agent states to pending
    setAgentStates({ ...DEFAULT_AGENT_STATES });
    setResearchResults(null);
    setStep("research");
  }, [contextData, answers]);

  // -------------------------------------------------------------------------
  // Transition: Step 3 → Step 4 (goToReport)
  // Called when all 4 research agents complete
  // -------------------------------------------------------------------------
  const goToReport = useCallback((report: FullReport) => {
    setResearchResults(report);
    setStep("report");
  }, []);

  // -------------------------------------------------------------------------
  // Reset: Any Step → Step 1 (resetToStart)
  // Called when user clicks "Новый анализ"
  // -------------------------------------------------------------------------
  const resetToStart = useCallback(() => {
    setStep("input");
    setIdeaText("");
    setContextData(null);
    setAnswers({});
    setAgentStates({ ...DEFAULT_AGENT_STATES });
    setResearchResults(null);
  }, []);

  // -------------------------------------------------------------------------
  // Handle answer selection on questions screen
  // -------------------------------------------------------------------------
  const handleAnswer = useCallback((field: string, value: string) => {
    setAnswers((prev) => ({ ...prev, [field]: value }));
  }, []);

  // -------------------------------------------------------------------------
  // Render the appropriate screen based on current step
  // -------------------------------------------------------------------------
  switch (step) {
    case "input":
      return (
        <IdeaInputScreen
          onSubmit={(idea, response) => {
            setIdeaText(idea);
            goToQuestions(response);
          }}
        />
      );

    case "questions":
      if (!contextData) {
        // Safety fallback — should not happen in normal flow
        return null;
      }
      return (
        <SmartQuestionsScreen
          summary={contextData.summary}
          context={contextData.context}
          questions={contextData.questions}
          answers={answers}
          onAnswer={handleAnswer}
          onStartResearch={goToResearch}
        />
      );

    case "research":
      return (
        <ResearchProgressScreen
          agents={agentStates}
          onComplete={goToReport}
          ideaText={ideaText}
          context={contextData?.context}
          onAgentUpdate={(agent, state) => {
            setAgentStates((prev) => ({ ...prev, [agent]: state }));
          }}
        />
      );

    case "report":
      if (!researchResults) {
        // Safety fallback — should not happen in normal flow
        return null;
      }
      return (
        <ReportScreen
          ideaText={ideaText}
          report={researchResults}
          onNewAnalysis={resetToStart}
        />
      );
  }
}

export default App;
