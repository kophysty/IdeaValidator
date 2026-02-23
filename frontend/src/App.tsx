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
import { ScreenTransition } from "./components/ScreenTransition";
import { ErrorBoundary } from "./components/ErrorBoundary";

// ---------------------------------------------------------------------------
// Demo report data for #demo-report testing route
// ---------------------------------------------------------------------------
const DEMO_REPORT: FullReport = {
  competitor_scout: {
    competitors: [
      {
        name: "Validately",
        url: "https://validately.com",
        description: "Платформа для UX-исследований и пользовательского тестирования с интеграцией AI.",
        pricing: "от $199/мес",
        strengths: ["Встроенное рекрутирование респондентов", "Интеграция с Figma и Sketch"],
        weaknesses: ["Нет анализа конкурентов", "Только англоязычный интерфейс"],
      },
      {
        name: "IdeaBuddy",
        url: "https://ideabuddy.com",
        description: "Инструмент для планирования и валидации бизнес-идей с шаблонами бизнес-планов.",
        pricing: "$15/мес",
        strengths: ["Простой интерфейс", "Шаблоны бизнес-планов", "Финансовые прогнозы"],
        weaknesses: ["Нет real-time research", "Устаревшие данные рынка"],
      },
      {
        name: "Gummysearch",
        url: "https://gummysearch.com",
        description: "Поиск и анализ аудитории Reddit для валидации идей и маркетинга.",
        pricing: "$29/мес",
        strengths: ["Глубокий анализ Reddit", "Отслеживание трендов"],
        weaknesses: ["Только Reddit", "Нет оценки идей"],
      },
      {
        name: "Exploding Topics",
        url: "https://explodingtopics.com",
        description: "Трендовый анализ для обнаружения растущих ниш и тем до их массового распространения.",
        pricing: "от $39/мес",
        strengths: ["Предсказание трендов", "Большая база данных", "API доступ"],
        weaknesses: ["Нет анализа конкуренции", "Высокая цена для стартапов"],
      },
      {
        name: "Starter Story",
        url: "https://starterstory.com",
        description: "База кейсов успешных стартапов с данными о доходах и стратегиях роста.",
        pricing: "$29/мес",
        strengths: ["Реальные кейсы", "Данные о доходах", "Большая база"],
        weaknesses: ["Нет автоматического анализа", "Bias к успешным историям"],
      },
    ],
    opportunity: "AI-валидация стартап-идей — формирующийся рынок без доминирующего игрока. Уникальная возможность занять нишу первым.",
    positioning_summary: "Преимущество первопроходца на русскоязычном рынке.",
  },
  market_analyst: {
    tam: "$4.7B",
    sam: "$840M",
    som: "$50M",
    stage: "growing",
    cagr: "12.5%",
    sources: [
      "https://www.grandviewresearch.com/industry-analysis/startup-market",
      "https://www.statista.com/statistics/startup-industry",
      "https://www.crunchbase.com/discover/funding-rounds",
    ],
  },
  user_voice: {
    items: [
      {
        source: "Reddit r/startups",
        title: "I built an AI tool to validate startup ideas — here's what I learned",
        url: "https://www.reddit.com/r/startups/comments/example1",
        summary: "Автор делится опытом создания инструмента валидации идей. Получил положительные отзывы, но отмечает сложности с получением реальных рыночных данных.",
        sentiment: "positive",
      },
      {
        source: "HackerNews",
        title: "Show HN: Instant startup idea validation with real market data",
        url: "https://news.ycombinator.com/item?id=example2",
        summary: "Обсуждение на HN показывает высокий интерес к автоматической валидации идей. Комментаторы отмечают важность real-time данных.",
        sentiment: "positive",
      },
      {
        source: "Reddit r/SaaS",
        title: "What tools do you use to validate SaaS ideas before building?",
        url: "https://www.reddit.com/r/SaaS/comments/example3",
        summary: "Пользователи жалуются на отсутствие комплексных инструментов для валидации. Большинство используют ручной research.",
        sentiment: "neutral",
      },
      {
        source: "HackerNews",
        title: "Why most startup validation tools give useless generic advice",
        url: "https://news.ycombinator.com/item?id=example4",
        summary: "Критика существующих инструментов валидации за generic LLM-ответы без реальных данных рынка и конкурентов.",
        sentiment: "negative",
      },
      {
        source: "Reddit r/Entrepreneur",
        title: "How I validated my startup idea in 24 hours using AI research",
        url: "https://www.reddit.com/r/Entrepreneur/comments/example5",
        summary: "Пост описывает успешный опыт быстрой валидации идеи с помощью AI-инструментов. 200+ апвотов.",
        sentiment: "positive",
      },
      {
        source: "HackerNews",
        title: "The problem with AI-powered market research tools",
        url: "https://news.ycombinator.com/item?id=example6",
        summary: "Автор указывает на проблемы точности данных в AI-инструментах, но признаёт их потенциал при правильной реализации.",
        sentiment: "neutral",
      },
    ],
    pain_points: [
      "Нет быстрого способа проверить идею без затрат",
      "Существующие инструменты дают generic ответы без реальных данных",
      "Сложно найти конкурентов в нишевых рынках",
    ],
    opportunities: [
      "Русскоязычный рынок валидации идей практически не занят — первопроходцы получат максимальное преимущество",
      "Интеграция real-time данных из нескольких источников даёт уникальное конкурентное преимущество",
      "Растущий тренд на no-code/low-code снижает барьер входа для потенциальных пользователей",
    ],
  },
  scorer: {
    total: 72,
    categories: [
      { name: "Рыночный потенциал", score: 80, comment: "Растущий рынок" },
      { name: "Уровень конкуренции", score: 65, comment: "Средняя конкуренция" },
      { name: "Уникальность", score: 75, comment: "Сильное отличие" },
      { name: "Реализуемость", score: 70, comment: "Технически возможно" },
      { name: "Монетизация", score: 68, comment: "Несколько моделей" },
    ],
    recommendations: [
      "Запустите лендинг с формой предзаказа, чтобы проверить спрос до начала разработки",
      "Проведите 10 глубинных интервью с потенциальными пользователями из целевого сегмента",
      "Создайте MVP с минимальным набором функций и запустите бета-тестирование в течение 4 недель",
    ],
    risks: [
      "Высокая зависимость от API Anthropic — рост цен может снизить маржинальность",
      "DuckDuckGo rate limits могут ограничить масштабирование",
    ],
    startup_wisdom: "Ваша идея — как хороший борщ: ингредиенты есть, осталось правильно приготовить!",
  },
};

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

function App() {
  // Demo mode: show report demo when URL hash is #demo-report
  if (window.location.hash === "#demo-report") {
    return (
      <ReportScreen
        ideaText="AI-сервис для мгновенной валидации стартап-идей с реальным research"
        report={DEMO_REPORT}
        onNewAnalysis={() => {
          window.location.hash = "";
          window.location.reload();
        }}
      />
    );
  }

  // Current wizard step
  const [step, setStep] = useState<WizardStep>("input");

  // Step 1: User's idea text
  const [ideaText, setIdeaText] = useState<string>("");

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
  // Retry Research: reset agent states and re-mount the research screen
  // -------------------------------------------------------------------------
  const retryResearch = useCallback(() => {
    setAgentStates({ ...DEFAULT_AGENT_STATES });
    setResearchResults(null);
    // Briefly switch to a different step to force re-mount of ResearchProgressScreen
    setStep("input");
    // Use microtask to ensure state update is applied before switching back
    Promise.resolve().then(() => setStep("research"));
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
  const renderScreen = () => {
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
            onRetry={retryResearch}
            onStartOver={resetToStart}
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
  };

  return (
    <ErrorBoundary onReset={resetToStart}>
      <ScreenTransition transitionKey={step} duration={300}>
        {renderScreen()}
      </ScreenTransition>
    </ErrorBoundary>
  );
}

export default App;
