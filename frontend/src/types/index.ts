/**
 * Central type re-exports for the IdeaValidator frontend.
 *
 * All backend-mirroring types are defined in ./api.ts.
 * This index re-exports them and adds wizard-specific types.
 */

// Re-export all API / backend-mirroring types
export type {
  IdeaInput,
  ContextData,
  ResearchInput,
  Question,
  AnalyzeIdeaResponse,
  Competitor,
  CompetitorAnalysis,
  MarketData,
  UserVoiceItem,
  UserVoiceData,
  ScoreCategory,
  IdeaScore,
  FullReport,
  AgentStatus,
  AgentName,
  ProgressEvent,
  ReportEvent,
} from "./api";

// ---------------------------------------------------------------------------
// Backward-compatible aliases
// ---------------------------------------------------------------------------

/** @deprecated Use ContextData instead. */
export type { ContextData as IdeaContext } from "./api";

/** @deprecated Use Question instead. */
export type { Question as ClarifyingQuestion } from "./api";

/** @deprecated Use UserVoiceItem instead. */
export type { UserVoiceItem as DiscussionItem } from "./api";

/** @deprecated Use FullReport instead. */
export type { FullReport as ResearchReport } from "./api";

/** @deprecated Use ProgressEvent instead. */
export type { ProgressEvent as AgentProgress } from "./api";

// ---------------------------------------------------------------------------
// Wizard State Types (frontend-only, not mirrored from backend)
// ---------------------------------------------------------------------------

/** The 4 steps of the wizard. */
export type WizardStep = "input" | "questions" | "research" | "report";

/** User answers to clarifying questions (field name -> selected option). */
export type UserAnswers = Record<string, string>;

/** Complete wizard state. */
export interface WizardState {
  step: WizardStep;
  ideaText: string;
  contextData: {
    context: import("./api").ContextData;
    summary: string;
    questions: import("./api").Question[];
  } | null;
  answers: UserAnswers;
  researchResults: import("./api").FullReport | null;
}
