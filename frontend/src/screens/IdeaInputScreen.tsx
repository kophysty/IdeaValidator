import { useState } from "react";
import { Lightbulb, ArrowRight, Loader2, AlertTriangle, WifiOff, ServerCrash } from "lucide-react";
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
  // Track error type to display appropriate icon and styling
  const [errorType, setErrorType] = useState<"network" | "server" | "unknown">("unknown");

  const canSubmit = idea.trim().length >= 10 && !loading;

  const handleSubmit = async () => {
    if (!canSubmit) return;
    setLoading(true);
    setError(null);
    setErrorType("unknown");
    try {
      const response = await analyzeIdea(idea.trim());
      onSubmit(idea.trim(), response);
    } catch (err) {
      if (err instanceof ApiError) {
        // Server returned an error response (4xx, 5xx)
        setErrorType("server");
        if (err.status === 422) {
          setError("Ошибка валидации: проверьте, что описание идеи корректно и содержит минимум 10 символов.");
        } else if (err.status === 429) {
          setError("Слишком много запросов. Пожалуйста, подождите немного и попробуйте снова.");
        } else if (err.status >= 500) {
          setError("Сервер временно недоступен. Пожалуйста, попробуйте снова через несколько секунд.");
        } else {
          setError(`Ошибка сервера (${err.status}). Пожалуйста, попробуйте ещё раз.`);
        }
      } else if (err instanceof Error) {
        // Network error (server unreachable, CORS, DNS, timeout)
        setErrorType("network");
        setError("Не удалось подключиться к серверу. Проверьте интернет-соединение и попробуйте снова.");
      } else {
        setErrorType("unknown");
        setError("Произошла неизвестная ошибка. Попробуйте ещё раз.");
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
              className="bg-danger-50 border border-danger-200 rounded-xl p-4 text-danger-700 text-sm flex items-start gap-3"
              role="alert"
              data-testid="error-message"
            >
              <div className="flex-shrink-0 mt-0.5">
                {errorType === "network" ? (
                  <WifiOff className="w-5 h-5 text-danger-500" />
                ) : errorType === "server" ? (
                  <ServerCrash className="w-5 h-5 text-danger-500" />
                ) : (
                  <AlertTriangle className="w-5 h-5 text-danger-500" />
                )}
              </div>
              <div>
                <p className="font-medium" data-testid="error-text">{error}</p>
                <p className="text-danger-500 text-xs mt-1">
                  Нажмите «Анализировать идею» чтобы попробовать снова
                </p>
              </div>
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
