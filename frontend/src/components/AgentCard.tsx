import type { LucideIcon } from "lucide-react";
import {
  Circle,
  Loader2,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { AgentStatus } from "../types";

// ---------------------------------------------------------------------------
// Accent colour presets for the 4 research agents
// ---------------------------------------------------------------------------

/** Supported accent colours for agent cards. */
export type AgentAccent = "blue" | "green" | "purple" | "orange";

/** Tailwind class groups keyed by accent colour. */
const accentClasses: Record<
  AgentAccent,
  { iconBg: string; iconText: string; ring: string; border: string }
> = {
  blue: {
    iconBg: "bg-blue-100",
    iconText: "text-blue-600",
    ring: "ring-blue-200",
    border: "border-blue-300",
  },
  green: {
    iconBg: "bg-green-100",
    iconText: "text-green-600",
    ring: "ring-green-200",
    border: "border-green-300",
  },
  purple: {
    iconBg: "bg-purple-100",
    iconText: "text-purple-600",
    ring: "ring-purple-200",
    border: "border-purple-300",
  },
  orange: {
    iconBg: "bg-orange-100",
    iconText: "text-orange-600",
    ring: "ring-orange-200",
    border: "border-orange-300",
  },
};

// ---------------------------------------------------------------------------
// Status icon helper
// ---------------------------------------------------------------------------

function StatusIcon({ status }: { status: AgentStatus }) {
  switch (status) {
    case "pending":
      return <Circle className="w-5 h-5 text-neutral-300" />;
    case "running":
      return <Loader2 className="w-5 h-5 text-primary-500 animate-spin" />;
    case "done":
      return <CheckCircle2 className="w-5 h-5 text-success-500" />;
    case "error":
      return <XCircle className="w-5 h-5 text-danger-500" />;
  }
}

// ---------------------------------------------------------------------------
// AgentCard component
// ---------------------------------------------------------------------------

export interface AgentCardProps {
  /** Display name of the agent (e.g. "Конкуренты"). */
  label: string;
  /** Lucide icon component for the agent type. */
  icon: LucideIcon;
  /** Accent colour for the icon background and running-state highlight. */
  accent: AgentAccent;
  /** Current agent status. */
  status: AgentStatus;
  /** Human-readable status message (e.g. "Ищем конкурентов..."). */
  message: string;
  /** Optional stagger index for entrance animation (1-4) */
  staggerIndex?: number;
}

/**
 * Agent status card used on the Research Progress screen (Step 3).
 *
 * Each card shows:
 * - A coloured icon circle (accent colour per agent type)
 * - Agent name + status message
 * - A status indicator icon (pending/running/done/error)
 *
 * When the agent is running the card gets a highlight ring + glow
 * using the agent's accent colour. Completed cards get a green border,
 * and errored cards get a red border.
 */
export function AgentCard({
  label,
  icon: Icon,
  accent,
  status,
  message,
  staggerIndex,
}: AgentCardProps) {
  const colors = accentClasses[accent];

  const isRunning = status === "running";
  const isDone = status === "done";
  const isError = status === "error";

  // Stagger class for entrance animation
  const staggerClass = staggerIndex
    ? `animate-agent-card-enter stagger-delay-${staggerIndex}`
    : "";

  return (
    <div
      data-testid={`agent-card-${accent}`}
      className={cn(
        // Base card styles
        "bg-white rounded-2xl shadow-sm border p-6 flex items-center gap-4",
        // Smooth transitions between all states
        "transition-all duration-300 ease-in-out",
        // Default border
        "border-neutral-200",
        // Pending state: subtle opacity
        !isRunning && !isDone && !isError && "opacity-80",
        // Running state: accent-coloured ring + border + shadow glow
        isRunning && [colors.border, "ring-2", colors.ring, "opacity-100 shadow-md"],
        // Done state: green border + full opacity + pulse animation
        isDone && "border-success-300 opacity-100 animate-agent-done-pulse",
        // Error state: red border + full opacity
        isError && "border-danger-300 opacity-100",
        // Entrance stagger animation
        staggerClass,
      )}
    >
      {/* Agent icon circle — always uses the agent's accent colour */}
      <div
        className={cn(
          "w-10 h-10 rounded-xl flex items-center justify-center shrink-0",
          colors.iconBg,
          colors.iconText,
        )}
      >
        <Icon className="w-5 h-5" />
      </div>

      {/* Agent name and status message */}
      <div className="flex-1 min-w-0">
        <h3 className="font-bold text-neutral-900">{label}</h3>
        <p
          className={cn(
            "text-sm truncate transition-colors duration-300",
            isDone && "text-success-600 font-medium",
            isError && "text-danger-600 font-medium",
            !isDone && !isError && "text-neutral-500",
          )}
        >
          {message}
        </p>
      </div>

      {/* Status indicator */}
      <StatusIcon status={status} />
    </div>
  );
}
