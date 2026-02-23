/**
 * API Client for IdeaValidator backend
 *
 * Makes REST calls to the FastAPI backend at http://localhost:8080.
 * When running through the Vite dev server, the /api proxy handles routing.
 *
 * All request/response types are imported from ../types/api.ts which mirrors
 * the backend Pydantic models 1:1.
 */

import type {
  IdeaInput,
  ContextData,
  Question,
  AnalyzeIdeaResponse,
  ResearchInput,
  FullReport,
  AgentName,
  AgentStatus,
  ProgressEvent,
} from "../types/api";

// Re-export types for backward compatibility (consumers that import from lib/api)
export type { IdeaInput, ContextData, Question, AnalyzeIdeaResponse };
export type { ResearchInput, FullReport, AgentName, AgentStatus, ProgressEvent };

// Backward-compatible aliases for types that were renamed
/** @deprecated Use ContextData instead. */
export type IdeaContext = ContextData;
/** @deprecated Use Question instead. */
export type ClarifyingQuestion = Question;
/** @deprecated Use IdeaInput instead. */
export type AnalyzeIdeaRequest = IdeaInput;
/** @deprecated Use ResearchInput instead. */
export type ResearchRequest = ResearchInput;
/** @deprecated Use FullReport instead. */
export type ResearchReport = FullReport;

// Base URL for API requests.
// In development with Vite proxy, we use relative paths ("/api/...").
// Can be overridden for production or direct backend access.
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8090";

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
    // For 422 validation errors, detail is an array of objects
    if (typeof body === "object" && body !== null && "detail" in body) {
      const detail = body.detail;
      if (typeof detail === "string") {
        message = detail;
      } else if (Array.isArray(detail)) {
        // FastAPI validation errors: [{loc: [...], msg: "...", type: "..."}]
        message = detail
          .map((err: { msg?: string; loc?: string[] }) => {
            const loc = err.loc ? err.loc.join(" → ") : "";
            return loc ? `${loc}: ${err.msg}` : (err.msg ?? String(err));
          })
          .join("; ");
      } else {
        message = JSON.stringify(detail);
      }
    } else {
      message = `HTTP ${response.status}: ${response.statusText}`;
    }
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
      body: JSON.stringify({ description } satisfies IdeaInput),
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

// ---------------------------------------------------------------------------
// SSE Types for Research Streaming
// ---------------------------------------------------------------------------

/** Callbacks for SSE research stream events */
export interface ResearchCallbacks {
  /** Called when an agent status update is received */
  onProgress: (progress: ProgressEvent) => void;
  /** Called when the final report is received */
  onReport: (report: FullReport) => void;
  /** Called when an error occurs (network, parse, or stream error) */
  onError: (error: Error) => void;
}

/** Handle returned by startResearch to allow aborting the stream */
export interface ResearchHandle {
  /** Abort the SSE stream connection */
  abort: () => void;
}

// ---------------------------------------------------------------------------
// SSE Stream Parser
// ---------------------------------------------------------------------------

/**
 * Parse raw SSE text into individual events.
 *
 * SSE format: lines of "event: <type>\ndata: <json>\n\n"
 * We accumulate lines and emit events when we hit a blank line.
 */
function parseSSEChunk(
  text: string,
  buffer: { current: string },
): Array<{ event: string; data: string }> {
  // Normalize line endings: \r\n → \n, standalone \r → \n
  buffer.current += text.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  const events: Array<{ event: string; data: string }> = [];

  // Split on double newlines (event boundaries)
  const parts = buffer.current.split("\n\n");

  // The last part may be incomplete — keep it in the buffer
  buffer.current = parts.pop() ?? "";

  for (const part of parts) {
    if (!part.trim()) continue;

    let eventType = "message";
    const dataLines: string[] = [];

    for (const line of part.split("\n")) {
      if (line.startsWith("event:")) {
        eventType = line.slice("event:".length).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice("data:".length).trim());
      }
      // Ignore comments (lines starting with ':') and other fields
    }

    if (dataLines.length > 0) {
      events.push({ event: eventType, data: dataLines.join("\n") });
    }
  }

  return events;
}

// ---------------------------------------------------------------------------
// SSE Research Function
// ---------------------------------------------------------------------------

/**
 * Start the research pipeline by POSTing to /api/research and reading the SSE stream.
 *
 * Unlike the native EventSource API (which only supports GET), this function
 * uses fetch() with a POST body and manually reads the response as a stream,
 * parsing SSE events from the text chunks.
 *
 * @param description - The original startup idea description
 * @param context - The extracted/confirmed context from the smart-questions step
 * @param callbacks - Object with onProgress, onReport, and onError callbacks
 * @returns A ResearchHandle with an abort() method to cancel the stream
 *
 * @example
 * ```ts
 * const handle = startResearch(
 *   "AI service for mobile app testing",
 *   { problem: "...", solution: "...", customer_type: "b2b", industry: "SaaS", geography: "global" },
 *   {
 *     onProgress: (p) => console.log(`${p.agent}: ${p.status} - ${p.message}`),
 *     onReport: (report) => console.log("Final report:", report),
 *     onError: (err) => console.error("Research error:", err),
 *   }
 * );
 *
 * // To cancel:
 * handle.abort();
 * ```
 */
export function startResearch(
  description: string,
  context: ContextData,
  callbacks: ResearchCallbacks,
): ResearchHandle {
  const controller = new AbortController();
  const { signal } = controller;

  // Normalize context values before sending to backend.
  // The smart-questions UI uses display labels (e.g. "B2B (бизнесы)")
  // but the backend expects machine values (e.g. "b2b").
  const CUSTOMER_TYPE_MAP: Record<string, "b2b" | "b2c" | "both"> = {
    "B2B (бизнесы)": "b2b",
    "B2C (потребители)": "b2c",
    "Оба": "both",
    b2b: "b2b",
    b2c: "b2c",
    both: "both",
  };

  const normalizedContext: ContextData = {
    ...context,
    customer_type: context.customer_type
      ? CUSTOMER_TYPE_MAP[context.customer_type] ?? context.customer_type
      : null,
  };

  // Launch the async stream reader (fire-and-forget, errors go to onError)
  (async () => {
    const url = `${BASE_URL}/api/research`;

    let response: Response;
    try {
      response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "text/event-stream",
        },
        body: JSON.stringify({
          description,
          context: normalizedContext,
        } satisfies ResearchInput),
        signal,
      });
    } catch (error) {
      // Don't call onError if we intentionally aborted
      if (signal.aborted) return;

      callbacks.onError(
        new Error(
          `Network error: unable to reach the server. Please check that the backend is running at ${BASE_URL}.`,
          { cause: error },
        ),
      );
      return;
    }

    if (!response.ok) {
      try {
        await handleErrorResponse(response);
      } catch (error) {
        callbacks.onError(error instanceof Error ? error : new Error(String(error)));
      }
      return;
    }

    // Read the stream
    const reader = response.body?.getReader();
    if (!reader) {
      callbacks.onError(new Error("Response body is not readable as a stream."));
      return;
    }

    const decoder = new TextDecoder();
    const buffer = { current: "" };

    try {
      while (true) {
        const { done, value } = await reader.read();

        if (done) break;

        // Decode the chunk and parse SSE events
        const text = decoder.decode(value, { stream: true });
        const events = parseSSEChunk(text, buffer);

        for (const sseEvent of events) {
          try {
            const data = JSON.parse(sseEvent.data);

            if (sseEvent.event === "progress") {
              callbacks.onProgress(data as ProgressEvent);
            } else if (sseEvent.event === "report") {
              callbacks.onReport(data as FullReport);
            }
            // Ignore unknown event types gracefully
          } catch (parseError) {
            // JSON parse error for a single event — log but continue
            console.warn(
              "Failed to parse SSE event data:",
              sseEvent.data,
              parseError,
            );
          }
        }
      }
    } catch (error) {
      // Don't call onError if we intentionally aborted
      if (signal.aborted) return;

      callbacks.onError(
        error instanceof Error
          ? error
          : new Error("Stream reading error", { cause: error }),
      );
    } finally {
      reader.releaseLock();
    }
  })();

  return {
    abort: () => controller.abort(),
  };
}
