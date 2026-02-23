import { useState, useEffect } from "react";
import {
  RadialBarChart,
  RadialBar,
  ResponsiveContainer,
  PolarAngleAxis,
} from "recharts";
import { Card } from "./Card";
import { Text } from "./Typography";

// ---------------------------------------------------------------------------
// Color helpers
// ---------------------------------------------------------------------------

/** Returns a color config based on score value: green >=70, yellow >=40, red <40 */
function getScoreColor(score: number): {
  fill: string;
  text: string;
  bg: string;
  label: string;
} {
  if (score >= 70) {
    return {
      fill: "#22c55e",       // success-500
      text: "text-success-500",
      bg: "bg-success-50",
      label: "Отличный потенциал",
    };
  }
  if (score >= 40) {
    return {
      fill: "#eab308",       // warning-500
      text: "text-warning-500",
      bg: "bg-warning-50",
      label: "Требует доработки",
    };
  }
  return {
    fill: "#ef4444",         // danger-500
    text: "text-danger-500",
    bg: "bg-danger-50",
    label: "Высокий риск",
  };
}

// ---------------------------------------------------------------------------
// IdeaScoreCard Component
// ---------------------------------------------------------------------------

interface IdeaScoreCardProps {
  /** The total idea score (0-100). */
  score: number;
  /** Additional CSS class names. */
  className?: string;
}

/**
 * Circular score progress bar using Recharts RadialBarChart.
 *
 * Displays a prominent circular gauge with the score 0-100 in the center,
 * color-coded green/yellow/red based on value.
 * Smooth animation on mount via animated score counter + Recharts built-in animation.
 */
export function IdeaScoreCard({ score, className }: IdeaScoreCardProps) {
  const color = getScoreColor(score);

  // Animated counter: counts from 0 to score on mount
  const [displayScore, setDisplayScore] = useState(0);

  useEffect(() => {
    // Reset on score change
    setDisplayScore(0);

    const duration = 1200; // ms
    const steps = 60;
    const increment = score / steps;
    let current = 0;
    let step = 0;

    const timer = setInterval(() => {
      step++;
      current = Math.min(Math.round(increment * step), score);
      setDisplayScore(current);
      if (step >= steps) {
        clearInterval(timer);
        setDisplayScore(score); // ensure exact final value
      }
    }, duration / steps);

    return () => clearInterval(timer);
  }, [score]);

  // Data for the RadialBarChart - single entry
  const chartData = [
    {
      name: "Score",
      value: score,
      fill: color.fill,
    },
  ];

  return (
    <Card
      padding="lg"
      className={`flex flex-col items-center justify-center ${className ?? ""}`}
      data-testid="idea-score-card"
    >
      {/* Circular progress bar */}
      <div className="relative w-[220px] h-[220px]">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            cx="50%"
            cy="50%"
            innerRadius="75%"
            outerRadius="100%"
            barSize={16}
            data={chartData}
            startAngle={90}
            endAngle={-270}
          >
            {/* Full-circle background track */}
            <PolarAngleAxis
              type="number"
              domain={[0, 100]}
              angleAxisId={0}
              tick={false}
            />
            <RadialBar
              dataKey="value"
              cornerRadius={10}
              background={{ fill: "#e2e8f0" }}
              animationDuration={1200}
              animationEasing="ease-out"
            />
          </RadialBarChart>
        </ResponsiveContainer>

        {/* Centered score number overlay */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span
            className={`text-6xl font-bold tabular-nums leading-none ${color.text}`}
            data-testid="score-value"
          >
            {displayScore}
          </span>
          <span className="text-sm text-neutral-400 mt-1">из 100</span>
        </div>
      </div>

      {/* Score label */}
      <div className={`mt-4 px-4 py-1.5 rounded-full ${color.bg}`}>
        <Text
          variant="muted"
          className={`!${color.text} font-semibold text-sm`}
          style={{ color: color.fill }}
        >
          {color.label}
        </Text>
      </div>
    </Card>
  );
}
