import { useState } from "react";
import { Lightbulb, ArrowRight } from "lucide-react";
import type { AnalyzeIdeaResponse } from "../types";
import { analyzeIdea, ApiError } from "../lib/api";
import { Layout } from "../components/Layout";
import { Card } from "../components/Card";
import { Heading, Text } from "../components/Typography";
import { Button } from "../components/Button";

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
          <textarea
            className="w-full h-32 p-4 border border-neutral-200 rounded-xl text-neutral-700 placeholder-neutral-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none text-base"
            placeholder="Опишите вашу стартап-идею в 1-2 предложениях"
            value={idea}
            onChange={(e) => setIdea(e.target.value)}
            data-testid="idea-input"
          />
          {error && (
            <div
              className="bg-danger-50 border border-danger-200 rounded-xl p-3 text-danger-700 text-sm"
              data-testid="error-message"
            >
              {error}
            </div>
          )}
          <Button
            variant="primary"
            size="md"
            fullWidth
            loading={loading}
            icon={!loading ? <ArrowRight className="w-5 h-5" /> : undefined}
            onClick={handleSubmit}
            disabled={!canSubmit}
            data-testid="analyze-button"
          >
            {loading ? "Анализируем..." : "Анализировать идею"}
          </Button>
        </div>
      </Card>
    </Layout>
  );
}
