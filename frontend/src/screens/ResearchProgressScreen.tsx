import { useEffect, useRef, useState } from "react";
import {
  Search,
  BarChart3,
  MessageSquare,
  Calculator,
  Clock,
  Loader2,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import type { AgentName, AgentStatus, FullReport, ContextData } from "../types";
import { startResearch } from "../lib/api";
import type { ProgressEvent } from "../lib/api";
import { Layout } from "../components/Layout";
import { Card } from "../components/Card";
import { Heading, Text } from "../components/Typography";

/** Track per-agent progress */
export interface AgentState {
  status: AgentStatus;
  message: string;
}

const DEFAULT_AGENT_STATES: Record<AgentName, AgentState> = {
  competitor_scout: { status: "pending", message: "Ожидание..." },
  market_analyst: { status: "pending", message: "Ожидание..." },
  user_voice: { status: "pending", message: "Ожидание..." },
  scorer: { status: "pending", message: "Ожидание..." },
};

interface ResearchProgressScreenProps {
  agents: Record<AgentName, AgentState>;
  onComplete: (report: FullReport) => void;
  /** The idea description to research */
  ideaText?: string;
  /** The extracted context */
  context?: ContextData;
  /** Callback to update agent states in parent */
  onAgentUpdate?: (agent: AgentName, state: AgentState) => void;
}

const agentConfig: Array<{
  key: AgentName;
  label: string;
  icon: typeof Search;
}> = [
  { key: "competitor_scout", label: "Конкуренты", icon: Search },
  { key: "market_analyst", label: "Рынок", icon: BarChart3 },
  { key: "user_voice", label: "Отзывы", icon: MessageSquare },
  { key: "scorer", label: "Оценка", icon: Calculator },
];

function StatusIcon({ status }: { status: AgentStatus }) {
  switch (status) {
    case "pending":
      return <Clock className="w-5 h-5 text-neutral-400" />;
    case "running":
      return <Loader2 className="w-5 h-5 text-primary-500 animate-spin" />;
    case "done":
      return <CheckCircle2 className="w-5 h-5 text-success-500" />;
    case "error":
      return <XCircle className="w-5 h-5 text-danger-500" />;
  }
}

/**
 * Step 3: Research Progress Screen
 *
 * Displays 4 agent cards with real-time status updates via SSE.
 * Uses Lucide icons for agent types and status indicators.
 */
export function ResearchProgressScreen({
  agents: externalAgents,
  onComplete,
  ideaText,
  context,
  onAgentUpdate,
}: ResearchProgressScreenProps) {
  // Local agent states for SSE-driven updates
  const [localAgents, setLocalAgents] = useState<Record<AgentName, AgentState>>(
    { ...DEFAULT_AGENT_STATES }
  );
  const [error, setError] = useState<string | null>(null);
  const handleRef = useRef<{ abort: () => void } | null>(null);
  const startedRef = useRef(false);

  // Stable refs for callbacks to avoid re-triggering useEffect
  const onCompleteRef = useRef(onComplete);
  onCompleteRef.current = onComplete;
  const onAgentUpdateRef = useRef(onAgentUpdate);
  onAgentUpdateRef.current = onAgentUpdate;

  // Use local agents when SSE is active, otherwise use external
  const agents = ideaText && context ? localAgents : externalAgents;

  // Start SSE stream once when component mounts (if ideaText and context are provided)
  useEffect(() => {
    if (!ideaText || !context) return;
    if (startedRef.current) return; // Only start once
    startedRef.current = true;

    // Reset states
    setLocalAgents({ ...DEFAULT_AGENT_STATES });
    setError(null);

    const handle = startResearch(ideaText, context, {
      onProgress: (progress: ProgressEvent) => {
        const newState: AgentState = {
          status: progress.status,
          message: progress.message,
        };
        setLocalAgents((prev) => ({
          ...prev,
          [progress.agent]: newState,
        }));
        onAgentUpdateRef.current?.(progress.agent, newState);
      },
      onReport: (report: FullReport) => {
        onCompleteRef.current(report);
      },
      onError: (err: Error) => {
        console.error("Research SSE error:", err);
        setError(err.message);
      },
    });

    handleRef.current = handle;

    return () => {
      handle.abort();
      startedRef.current = false; // Allow restart if remounted
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ideaText, context]);

  return (
    <Layout variant="neutral" centered>
      <div data-testid="screen-research" className="space-y-6">
        <div className="text-center mb-2">
          <Heading level={1}>Исследуем вашу идею</Heading>
          <Text variant="muted" className="mt-2">
            4 AI-агента работают параллельно
          </Text>
        </div>

        {agentConfig.map(({ key, label, icon: Icon }) => {
          const agent = agents[key];
          const isRunning = agent.status === "running";
          const isDone = agent.status === "done";
          const isError = agent.status === "error";

          return (
            <Card
              key={key}
              variant={
                isRunning
                  ? "highlight"
                  : isDone
                    ? "success"
                    : isError
                      ? "danger"
                      : "default"
              }
              padding="md"
              className="flex items-center gap-4"
            >
              <div
                className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${
                  isRunning
                    ? "bg-primary-100 text-primary-600"
                    : isDone
                      ? "bg-success-100 text-success-600"
                      : isError
                        ? "bg-danger-100 text-danger-600"
                        : "bg-neutral-100 text-neutral-500"
                }`}
              >
                <Icon className="w-5 h-5" />
              </div>
              <div className="flex-1 min-w-0">
                <h3 className="font-bold text-neutral-900">{label}</h3>
                <p className="text-sm text-neutral-500 truncate">
                  {agent.message}
                </p>
              </div>
              <StatusIcon status={agent.status} />
            </Card>
          );
        })}

        {error && (
          <Card variant="danger" padding="md">
            <Text variant="small" className="text-danger-700">
              Ошибка: {error}
            </Text>
          </Card>
        )}
      </div>
    </Layout>
  );
}
