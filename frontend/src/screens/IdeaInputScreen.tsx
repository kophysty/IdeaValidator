import { useState } from "react";
import type { AnalyzeIdeaResponse } from "../types";
import { analyzeIdea, ApiError } from "../lib/api";

interface IdeaInputScreenProps {
  onSubmit: (ideaText: string, response: AnalyzeIdeaResponse) => void;
}

/**
 * Step 1: Idea Input Screen
 *
 * Hero section with gradient background, textarea for idea description,
 * and "Анализировать идею" button. Calls POST /api/analyze-idea on submit.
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
    <div
      data-testid="screen-input"
      className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-50 to-accent-400/10"
    >
      <div className="bg-white rounded-2xl shadow-sm border border-neutral-200 p-8 max-w-2xl w-full mx-4">
        <h1 className="text-4xl font-bold tracking-tight text-neutral-900 text-center mb-2">
          IDea Validator
        </h1>
        <p className="text-neutral-500 text-center mb-8">
          Мгновенная валидация стартап-идей с помощью AI
        </p>
        <div className="space-y-4">
          <textarea
            className="w-full h-32 p-4 border border-neutral-200 rounded-xl text-neutral-700 placeholder-neutral-400 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none"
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
          <button
            className="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium py-3 px-6 rounded-xl transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
            onClick={handleSubmit}
            disabled={!canSubmit}
            data-testid="analyze-button"
          >
            {loading ? "Анализируем..." : "Анализировать идею"}
          </button>
        </div>
        <p className="text-xs text-neutral-400 text-center mt-6">
          Powered by SuperMVP.space
        </p>
      </div>
    </div>
  );
}
