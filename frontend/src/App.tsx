import { useState, useCallback } from "react";
import type {
  WizardStep,
  UserAnswers,
  ResearchReport,
  AgentName,
} from "./types";
import type { AnalyzeIdeaResponse, IdeaContext } from "./lib/api";
import {
  IdeaInputScreen,
  SmartQuestionsScreen,
  ResearchProgressScreen,
  ReportScreen,
} from "./screens";
import type { AgentState } from "./screens";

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

function App() {
  // Current wizard step
  const [step, setStep] = useState<WizardStep>("input");

  // Step 1: User's idea text
  const [ideaText, setIdeaText] = useState<string>("");

  // Step 2: Context extracted by LLM + clarifying questions
  const [contextData, setContextData] = useState<{
    context: IdeaContext;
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
  const [researchResults, setResearchResults] = useState<ResearchReport | null>(
    null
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
  // Called when user clicks "Начать анализ" after answering questions
  // -------------------------------------------------------------------------
  const goToResearch = useCallback(() => {
    // Reset agent states to pending
    setAgentStates({ ...DEFAULT_AGENT_STATES });
    setResearchResults(null);
    setStep("research");
  }, []);

  // -------------------------------------------------------------------------
  // Transition: Step 3 → Step 4 (goToReport)
  // Called when all 4 research agents complete
  // -------------------------------------------------------------------------
  const goToReport = useCallback((report: ResearchReport) => {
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
