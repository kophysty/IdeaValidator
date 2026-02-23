import { useEffect, useRef, useState } from "react";
import {
  Search,
  BarChart3,
  MessageSquare,
  Calculator,
} from "lucide-react";
import type { AgentName, AgentStatus, FullReport, ContextData } from "../types";
import { startResearch } from "../lib/api";
import type { ProgressEvent } from "../lib/api";
import { Layout } from "../components/Layout";
import { Card } from "../components/Card";
import { Heading, Text } from "../components/Typography";
import { AgentCard } from "../components/AgentCard";
import type { AgentAccent } from "../components/AgentCard";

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
  accent: AgentAccent;
}> = [
  { key: "competitor_scout", label: "Конкуренты", icon: Search, accent: "blue" },
  { key: "market_analyst", label: "Рынок", icon: BarChart3, accent: "green" },
  { key: "user_voice", label: "Отзывы", icon: MessageSquare, accent: "purple" },
  { key: "scorer", label: "Оценка", icon: Calculator, accent: "orange" },
];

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
  const transitionTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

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
        // Step 5: Close SSE connection immediately after report received
        handleRef.current?.abort();
        handleRef.current = null;

        // Step 3: Brief delay (0.8s) so the user sees all agents as "done"
        // before auto-transitioning to the report dashboard.
        transitionTimerRef.current = setTimeout(() => {
          transitionTimerRef.current = null;
          onCompleteRef.current(report);
        }, 800);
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
      // Clear any pending transition timer on unmount
      if (transitionTimerRef.current) {
        clearTimeout(transitionTimerRef.current);
        transitionTimerRef.current = null;
      }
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

        {agentConfig.map(({ key, label, icon, accent }) => {
          const agent = agents[key];
          return (
            <AgentCard
              key={key}
              label={label}
              icon={icon}
              accent={accent}
              status={agent.status}
              message={agent.message}
            />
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
