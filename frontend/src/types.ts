/**
 * TypeScript types for the IdeaValidator wizard state machine.
 *
 * These types represent the data flowing through the 4-step wizard:
 *   input → questions → research → report
 */

// Re-export API types used in wizard state
export type {
  IdeaContext,
  ClarifyingQuestion,
  AnalyzeIdeaResponse,
} from "./lib/api";

// ---------------------------------------------------------------------------
// Research & Report Data Schemas
// ---------------------------------------------------------------------------

/** A single competitor discovered by the Competitor Scout agent */
export interface Competitor {
  name: string;
  url: string;
  description: string;
  pricing: string | null;
  strengths: string[];
  weaknesses: string[];
}

/** Result from the Competitor Scout research agent */
export interface CompetitorAnalysis {
  competitors: Competitor[];
  opportunity: string;
  positioning_summary: string;
}

/** Market data from the Market Analyst research agent */
export interface MarketData {
  tam: string;
  sam: string;
  som: string;
  stage: "growing" | "emerging" | "mature";
  cagr: string;
  sources: string[];
}

/** A single discussion item from Reddit or HackerNews */
export interface DiscussionItem {
  source: string;
  title: string;
  url: string;
  summary: string;
  sentiment: "positive" | "negative" | "neutral";
}

/** Result from the User Voice research agent */
export interface UserVoiceData {
  items: DiscussionItem[];
  pain_points: string[];
  opportunities: string[];
}

/** A single scoring subcategory */
export interface ScoreCategory {
  name: string;
  score: number;
  comment: string;
}

/** Final scoring and recommendations from the Scorer agent */
export interface IdeaScore {
  total: number;
  categories: ScoreCategory[];
  recommendations: string[];
  risks: string[];
  startup_wisdom: string;
}

// ---------------------------------------------------------------------------
// Research Agent Progress
// ---------------------------------------------------------------------------

/** Possible statuses for a research agent */
export type AgentStatus = "pending" | "running" | "done" | "error";

/** Names of the 4 research agents */
export type AgentName =
  | "competitor_scout"
  | "market_analyst"
  | "user_voice"
  | "scorer";

/** Progress update for a single research agent (from SSE) */
export interface AgentProgress {
  agent: AgentName;
  status: AgentStatus;
  message: string;
  data?: unknown;
}

// ---------------------------------------------------------------------------
// Full Research Report
// ---------------------------------------------------------------------------

/** The complete research report combining all agent results */
export interface ResearchReport {
  competitor_scout: CompetitorAnalysis;
  market_analyst: MarketData;
  user_voice: UserVoiceData;
  scorer: IdeaScore;
}

// ---------------------------------------------------------------------------
// Wizard State Machine
// ---------------------------------------------------------------------------

/** The 4 steps of the wizard */
export type WizardStep = "input" | "questions" | "research" | "report";

/** User answers to clarifying questions (field name → selected option) */
export type UserAnswers = Record<string, string>;

/** Complete wizard state */
export interface WizardState {
  step: WizardStep;
  ideaText: string;
  contextData: {
    context: import("./lib/api").IdeaContext;
    summary: string;
    questions: import("./lib/api").ClarifyingQuestion[];
  } | null;
  answers: UserAnswers;
  researchResults: ResearchReport | null;
}
