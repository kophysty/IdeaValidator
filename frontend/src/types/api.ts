/**
 * TypeScript type definitions that mirror all backend Pydantic models.
 *
 * These types correspond 1:1 with the models defined in:
 *   - backend/app/models/idea.py
 *   - backend/app/models/research.py
 *   - backend/app/models/report.py
 *
 * They also include SSE event types used in the research streaming pipeline.
 */

// ---------------------------------------------------------------------------
// Request Models (from backend/app/models/idea.py)
// ---------------------------------------------------------------------------

/** Request body for POST /api/analyze-idea (mirrors IdeaInput Pydantic model). */
export interface IdeaInput {
  /** Startup idea description (minimum 10 characters). */
  description: string;
}

/** Structured context extracted from the idea by the LLM (mirrors ContextData Pydantic model).
 *  All fields are optional — null means the LLM could not determine the value. */
export interface ContextData {
  /** The core problem the startup idea addresses. */
  problem: string | null;
  /** The proposed solution approach. */
  solution: string | null;
  /** Target customer segment: b2b, b2c, both, or null if unknown. */
  customer_type: "b2b" | "b2c" | "both" | null;
  /** Industry or market vertical (e.g., 'SaaS', 'FinTech', 'EdTech'). */
  industry: string | null;
  /** Target geography (e.g., 'russia_cis', 'global', 'specific'). */
  geography: string | null;
}

/** A clarifying question generated for an undetermined context field (mirrors ClarifyingQuestion). */
export interface Question {
  /** The ContextData field this question is about. */
  field: string;
  /** The question text (in Russian). */
  question: string;
  /** Possible answer options for the user to choose from. */
  options: string[];
}

/** Response body from POST /api/analyze-idea (mirrors AnalyzeIdeaResponse). */
export interface AnalyzeIdeaResponse {
  /** Extracted context about the startup idea. */
  context: ContextData;
  /** Summary of the idea in Russian. */
  summary: string;
  /** Clarifying questions for undetermined context fields (0-3 items). */
  questions: Question[];
}

// ---------------------------------------------------------------------------
// Research Input (from backend/app/models/research.py)
// ---------------------------------------------------------------------------

/** Request body for starting the research pipeline (mirrors ResearchInput). */
export interface ResearchInput {
  /** The original startup idea description. */
  description: string;
  /** Extracted and user-confirmed context about the idea. */
  context: ContextData;
}

// ---------------------------------------------------------------------------
// Competitor Scout Models (from backend/app/models/report.py)
// ---------------------------------------------------------------------------

/** A single competitor discovered by the Competitor Scout agent (mirrors Competitor). */
export interface Competitor {
  /** Competitor company or product name. */
  name: string;
  /** URL to the competitor's website. */
  url: string;
  /** Brief description of the competitor (1-2 sentences). */
  description: string;
  /** Pricing information (e.g., 'от $450/мес') or null if unknown. */
  pricing: string | null;
  /** List of competitor strengths. */
  strengths: string[];
  /** List of competitor weaknesses. */
  weaknesses: string[];
}

/** Result from the Competitor Scout research agent (mirrors CompetitorAnalysis). */
export interface CompetitorAnalysis {
  /** List of discovered competitors (5-8 items). */
  competitors: Competitor[];
  /** Where the startup idea can win against existing competitors. */
  opportunity: string;
  /** Overall competitive positioning summary. */
  positioning_summary: string;
}

// ---------------------------------------------------------------------------
// Market Analyst Models (from backend/app/models/report.py)
// ---------------------------------------------------------------------------

/** Market data from the Market Analyst research agent (mirrors MarketData). */
export interface MarketData {
  /** Total Addressable Market size (e.g., '$4.7B'). */
  tam: string;
  /** Serviceable Addressable Market size (e.g., '$840M'). */
  sam: string;
  /** Serviceable Obtainable Market size (e.g., '$50M'). */
  som: string;
  /** Current market stage. */
  stage: "growing" | "emerging" | "mature";
  /** Compound Annual Growth Rate (e.g., '12.5%'). */
  cagr: string;
  /** Source URLs used for market data (up to 5). */
  sources: string[];
}

// ---------------------------------------------------------------------------
// User Voice Models (from backend/app/models/report.py)
// ---------------------------------------------------------------------------

/** A single discussion item from Reddit or HackerNews (mirrors UserVoiceItem). */
export interface UserVoiceItem {
  /** Discussion source (e.g., 'Reddit r/startups', 'HackerNews'). */
  source: string;
  /** Discussion title. */
  title: string;
  /** URL to the discussion. */
  url: string;
  /** Brief summary of the discussion content. */
  summary: string;
  /** Overall sentiment of the discussion. */
  sentiment: "positive" | "negative" | "neutral";
}

/** Result from the User Voice research agent (mirrors UserVoiceData). */
export interface UserVoiceData {
  /** List of relevant discussion items from Reddit/HN. */
  items: UserVoiceItem[];
  /** Synthesized pain points (3-5 items). */
  pain_points: string[];
  /** Synthesized opportunities (2-3 items). */
  opportunities: string[];
}

// ---------------------------------------------------------------------------
// Scorer Models (from backend/app/models/report.py)
// ---------------------------------------------------------------------------

/** A single scoring subcategory with a 0-100 score (mirrors ScoreCategory). */
export interface ScoreCategory {
  /** Category name (e.g., 'Рыночный потенциал', 'Уровень конкуренции'). */
  name: string;
  /** Score from 0 to 100. */
  score: number;
  /** Brief comment explaining the score. */
  comment: string;
}

/** Final scoring and recommendations from the Scorer agent (mirrors IdeaScore). */
export interface IdeaScore {
  /** Overall idea score from 0 to 100. */
  total: number;
  /** Score breakdown by category (5 categories). */
  categories: ScoreCategory[];
  /** Actionable recommendations (exactly 3). */
  recommendations: string[];
  /** Identified risks (2-3 items). */
  risks: string[];
  /** Witty Russian joke/metaphor based on the analysis results. */
  startup_wisdom: string;
}

// ---------------------------------------------------------------------------
// Full Report (from backend/app/models/report.py)
// ---------------------------------------------------------------------------

/** The complete research report combining all agent results (mirrors FullReport). */
export interface FullReport {
  /** Competitor analysis results. */
  competitor_scout: CompetitorAnalysis;
  /** Market analysis results. */
  market_analyst: MarketData;
  /** User voice research results. */
  user_voice: UserVoiceData;
  /** Scoring and recommendations. */
  scorer: IdeaScore;
}

// ---------------------------------------------------------------------------
// Agent Status & SSE Event Types
// ---------------------------------------------------------------------------

/** Possible statuses for a research agent. */
export type AgentStatus = "pending" | "running" | "done" | "error";

/** Names of the 4 research agents. */
export type AgentName =
  | "competitor_scout"
  | "market_analyst"
  | "user_voice"
  | "scorer";

/** SSE 'progress' event data — status update for a single research agent. */
export interface ProgressEvent {
  /** Which agent is reporting. */
  agent: AgentName;
  /** Current status of the agent. */
  status: AgentStatus;
  /** Human-readable status message. */
  message: string;
  /** Optional payload (e.g., partial data from the agent). */
  data?: unknown;
}

/** SSE 'report' event data — the final complete research report. */
export type ReportEvent = FullReport;
