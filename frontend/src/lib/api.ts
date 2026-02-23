/**
 * API Client for IdeaValidator backend
 *
 * Makes REST calls to the FastAPI backend at http://localhost:8080.
 * When running through the Vite dev server, the /api proxy handles routing.
 */

// Base URL for API requests.
// In development with Vite proxy, we use relative paths ("/api/...").
// Can be overridden for production or direct backend access.
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8085";

// ---------------------------------------------------------------------------
// Request / Response Types
// ---------------------------------------------------------------------------

/** Request body for POST /api/analyze-idea */
export interface AnalyzeIdeaRequest {
  description: string;
}

/** Extracted context about the startup idea */
export interface IdeaContext {
  problem: string | null;
  solution: string | null;
  customer_type: "b2b" | "b2c" | "both" | null;
  industry: string | null;
  geography: "russia_cis" | "global" | "specific" | null;
}

/** A clarifying question generated when a context field is null */
export interface ClarifyingQuestion {
  field: string;
  question: string;
  options: string[];
}

/** Response body from POST /api/analyze-idea */
export interface AnalyzeIdeaResponse {
  context: IdeaContext;
  summary: string;
  questions: ClarifyingQuestion[];
}

// ---------------------------------------------------------------------------
// Error Handling
// ---------------------------------------------------------------------------

/** Custom error class for API errors with status code and details */
export class ApiError extends Error {
  public readonly status: number;
  public readonly details: unknown;

  constructor(message: string, status: number, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

/**
 * Parse an error response body and throw a meaningful ApiError.
 */
async function handleErrorResponse(response: Response): Promise<never> {
  let details: unknown;
  let message: string;

  try {
    const body = await response.json();
    details = body;
    // FastAPI typically returns { "detail": "..." } on errors
    message =
      typeof body === "object" && body !== null && "detail" in body
        ? String(body.detail)
        : `HTTP ${response.status}: ${response.statusText}`;
  } catch {
    message = `HTTP ${response.status}: ${response.statusText}`;
  }

  throw new ApiError(message, response.status, details);
}

// ---------------------------------------------------------------------------
// API Functions
// ---------------------------------------------------------------------------

/**
 * Analyze a startup idea by sending it to the backend.
 *
 * Sends a POST request to /api/analyze-idea with the idea description.
 * Returns the extracted context, summary, and any clarifying questions.
 *
 * @param description - The startup idea description (minimum 10 characters)
 * @returns The analysis response with context, summary, and questions
 * @throws {ApiError} When the server returns a non-OK status
 * @throws {Error} When a network error occurs
 */
export async function analyzeIdea(
  description: string,
): Promise<AnalyzeIdeaResponse> {
  const url = `${BASE_URL}/api/analyze-idea`;

  let response: Response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ description } satisfies AnalyzeIdeaRequest),
    });
  } catch (error) {
    // Network error (server unreachable, CORS, DNS failure, etc.)
    throw new Error(
      `Network error: unable to reach the server. Please check that the backend is running at ${BASE_URL}.`,
      { cause: error },
    );
  }

  if (!response.ok) {
    await handleErrorResponse(response);
  }

  return (await response.json()) as AnalyzeIdeaResponse;
}
