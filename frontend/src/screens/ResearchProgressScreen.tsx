import type { AgentName, AgentStatus, ResearchReport } from "../types";

/** Track per-agent progress */
export interface AgentState {
  status: AgentStatus;
  message: string;
}

interface ResearchProgressScreenProps {
  agents: Record<AgentName, AgentState>;
  onComplete: (report: ResearchReport) => void;
}

/**
 * Step 3: Research Progress Screen
 *
 * Displays 4 agent cards with real-time status updates via SSE.
 * Auto-transitions to report when all agents complete.
 */
export function ResearchProgressScreen({
  agents,
  onComplete,
}: ResearchProgressScreenProps) {
  void onComplete; // will be used when SSE is implemented

  const agentConfig: Array<{
    key: AgentName;
    label: string;
    icon: string;
  }> = [
    { key: "competitor_scout", label: "Конкуренты", icon: "🔍" },
    { key: "market_analyst", label: "Рынок", icon: "📊" },
    { key: "user_voice", label: "Отзывы", icon: "💬" },
    { key: "scorer", label: "Оценка", icon: "🧮" },
  ];

  function statusIcon(status: AgentStatus): string {
    switch (status) {
      case "pending":
        return "⭕";
      case "running":
        return "⏳";
      case "done":
        return "✅";
      case "error":
        return "❌";
    }
  }

  return (
    <div data-testid="screen-research" className="min-h-screen flex items-center justify-center bg-neutral-50">
      <div className="max-w-xl w-full mx-4 space-y-6">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold tracking-tight text-neutral-900 mb-2">
            Исследуем вашу идею
          </h1>
          <p className="text-neutral-500">4 AI-агента работают параллельно</p>
        </div>

        {agentConfig.map(({ key, label, icon }) => {
          const agent = agents[key];
          const isRunning = agent.status === "running";
          const isDone = agent.status === "done";
          const isError = agent.status === "error";
          return (
            <div
              key={key}
              className={`bg-white rounded-2xl shadow-sm border p-5 flex items-center gap-4 transition-all ${
                isRunning
                  ? "border-primary-300 ring-2 ring-primary-100"
                  : isDone
                    ? "border-success-300"
                    : isError
                      ? "border-danger-300"
                      : "border-neutral-200"
              }`}
            >
              <span className="text-2xl">{icon}</span>
              <div className="flex-1">
                <h3 className="font-bold text-neutral-900">{label}</h3>
                <p className="text-sm text-neutral-500">{agent.message}</p>
              </div>
              <span className="text-xl">{statusIcon(agent.status)}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
