import { useState } from "react";
import { Lightbulb, ArrowRight, Loader2 } from "lucide-react";
import type { AnalyzeIdeaResponse } from "../types";
import { analyzeIdea, ApiError } from "../lib/api";
import { Layout } from "../components/Layout";
import { Card } from "../components/Card";
import { Heading, Text } from "../components/Typography";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

interface IdeaInputScreenProps {
  onSubmit: (ideaText: string, response: AnalyzeIdeaResponse) => void;
}

/**
 * Step 1: Idea Input Screen
 *
 * Hero section with gradient background (indigo -> purple), textarea for idea
 * description, and "Анализировать идею" button. Calls POST /api/analyze-idea.
 */
export function IdeaInputScreen({ onSubmit }: IdeaInputScreenProps) {
  const [idea, setIdea] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canSubmit = idea.trim().length >= 10 && !loading;

  const handleSubmit = async () => {
    if (!canSubmit) return;
    setLoading(true);
    setError(null);
    try {
      const response = await analyzeIdea(idea.trim());
      onSubmit(idea.trim(), response);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`Ошибка сервера (${err.status}): ${err.message}`);
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Произошла неизвестная ошибка");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout variant="gradient" centered footer="Powered by SuperMVP.space">
      <Card padding="lg" data-testid="screen-input">
        {/* Title with icon */}
        <div className="flex items-center justify-center gap-3 mb-2">
          <Lightbulb className="w-8 h-8 text-primary-500" />
          <Heading level={1} className="text-center">
            IDea Validator
          </Heading>
        </div>
        <Text variant="muted" className="text-center mb-8">
          Мгновенная валидация стартап-идей с помощью AI
        </Text>

        <div className="space-y-4">
          <div className="space-y-2">
            <Textarea
              className="min-h-32 p-4 rounded-xl text-neutral-700 placeholder-neutral-400 resize-none text-base focus-visible:ring-primary-500/50 focus-visible:border-primary-500"
              placeholder="Опишите вашу стартап-идею в 1-2 предложениях"
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
              data-testid="idea-input"
            />
            <div className="flex items-center justify-between px-1">
              <p
                className={`text-xs transition-colors ${
                  idea.trim().length > 0 && idea.trim().length < 10
                    ? "text-danger-500"
                    : "text-neutral-400"
                }`}
                data-testid="validation-hint"
              >
                {idea.trim().length === 0
                  ? "Минимум 10 символов"
                  : idea.trim().length < 10
                    ? `Ещё ${10 - idea.trim().length} символов`
                    : "Готово к анализу"}
              </p>
              <span
                className={`text-xs tabular-nums ${
                  idea.trim().length < 10 ? "text-neutral-400" : "text-success-500"
                }`}
                data-testid="char-count"
              >
                {idea.trim().length}/10
              </span>
            </div>
          </div>
          {error && (
            <div
              className="bg-danger-50 border border-danger-200 rounded-xl p-3 text-danger-700 text-sm"
              data-testid="error-message"
            >
              {error}
            </div>
          )}
          <Button
            variant="default"
            size="lg"
            className="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium text-base rounded-xl py-3 cursor-pointer"
            onClick={handleSubmit}
            disabled={!canSubmit}
            data-testid="analyze-button"
          >
            {loading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Анализируем...
              </>
            ) : (
              <>
                Анализировать идею
                <ArrowRight className="w-5 h-5" />
              </>
            )}
          </Button>
        </div>
      </Card>
    </Layout>
  );
}
