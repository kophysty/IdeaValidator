import { MessageSquare, ExternalLink } from "lucide-react";
import { cn } from "@/lib/utils";
import { Card, CardHeader } from "./Card";
import { Badge } from "./Typography";
import type { UserVoiceItem } from "../types";

// ---------------------------------------------------------------------------
// DiscussionsCard Component
// ---------------------------------------------------------------------------

interface DiscussionsCardProps {
  /** List of 5-8 discussion items from UserVoiceData.items */
  items: UserVoiceItem[];
  /** Additional CSS class names */
  className?: string;
}

/**
 * Determines if the source is Reddit or HackerNews.
 * Returns a simplified label for the badge.
 */
function getSourceLabel(source: string): "Reddit" | "HN" {
  if (source.toLowerCase().includes("reddit")) {
    return "Reddit";
  }
  return "HN";
}

/**
 * Returns the badge color based on sentiment.
 */
function getSentimentColor(sentiment: string): "success" | "danger" | "neutral" {
  switch (sentiment) {
    case "positive":
      return "success";
    case "negative":
      return "danger";
    default:
      return "neutral";
  }
}

/**
 * Returns a human-readable Russian label for sentiment.
 */
function getSentimentLabel(sentiment: string): string {
  switch (sentiment) {
    case "positive":
      return "Позитивный";
    case "negative":
      return "Негативный";
    default:
      return "Нейтральный";
  }
}

/**
 * "Обсуждения" card for the Report Dashboard (Screen 4).
 *
 * Displays 5-8 discussion items from Reddit/HN in a vertical list.
 * Each item shows: clickable title (new tab), brief summary,
 * source badge (Reddit/HN), and sentiment badge (positive/negative/neutral).
 */
export function DiscussionsCard({ items, className }: DiscussionsCardProps) {
  if (!items || items.length === 0) {
    return null;
  }

  return (
    <Card
      variant="default"
      padding="md"
      className={className}
      data-testid="discussions-card"
    >
      <CardHeader
        icon={<MessageSquare className="w-6 h-6 text-primary-600" />}
        title="Обсуждения"
        subtitle={`${items.length} релевантных обсуждений с Reddit и HackerNews`}
      />

      <div className="mt-4 space-y-4" data-testid="discussions-list">
        {items.map((item, index) => {
          const sourceLabel = getSourceLabel(item.source);
          const sentimentColor = getSentimentColor(item.sentiment);
          const sentimentLabel = getSentimentLabel(item.sentiment);

          return (
            <div
              key={index}
              className={cn(
                "rounded-xl border border-neutral-100 bg-neutral-50/50 p-4",
                "transition-all hover:border-neutral-200 hover:bg-white hover:shadow-sm"
              )}
              data-testid="discussion-item"
            >
              {/* Title + Badges row */}
              <div className="flex flex-col sm:flex-row sm:items-start gap-2">
                <a
                  href={item.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-start gap-1.5 text-sm font-semibold text-neutral-900 hover:text-primary-600 hover:underline transition-colors flex-1 min-w-0"
                  data-testid="discussion-title"
                >
                  <ExternalLink className="w-3.5 h-3.5 mt-0.5 shrink-0 text-neutral-400" />
                  <span className="line-clamp-2">{item.title}</span>
                </a>

                <div className="flex items-center gap-2 shrink-0">
                  {/* Source badge */}
                  <Badge
                    color={sourceLabel === "Reddit" ? "accent" : "primary"}
                    className="text-[11px]"
                    data-testid="discussion-source"
                  >
                    {sourceLabel}
                  </Badge>

                  {/* Sentiment badge */}
                  <Badge
                    color={sentimentColor}
                    className="text-[11px]"
                    data-testid="discussion-sentiment"
                  >
                    {sentimentLabel}
                  </Badge>
                </div>
              </div>

              {/* Summary */}
              {item.summary && (
                <p
                  className="mt-2 text-sm text-neutral-600 leading-relaxed line-clamp-3"
                  data-testid="discussion-summary"
                >
                  {item.summary}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </Card>
  );
}
