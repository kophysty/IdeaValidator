import { useState } from "react";
import { Brain, Play, Building2, Users, Globe } from "lucide-react";
import type { ContextData, UserAnswers } from "../types";
import { Layout } from "../components/Layout";
import { Card, CardHeader } from "../components/Card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/Button";

interface SmartQuestionsScreenProps {
  summary: string;
  context: ContextData;
  questions: Array<{
    field: string;
    question: string;
    options: string[];
  }>;
  answers: UserAnswers;
  onAnswer: (field: string, value: string) => void;
  onStartResearch: () => void;
}

/**
 * Step 2: Smart Questions Screen
 *
 * Displays LLM interpretation summary, context badges, clarifying questions
 * with clickable option buttons, and "Начать анализ" button.
 */
export function SmartQuestionsScreen({
  summary,
  context,
  questions,
  answers,
  onAnswer,
  onStartResearch,
}: SmartQuestionsScreenProps) {
  const [startingResearch, setStartingResearch] = useState(false);

  const handleStartResearch = () => {
    setStartingResearch(true);
    // Brief loading indicator before transitioning to research screen
    setTimeout(() => {
      onStartResearch();
    }, 400);
  };

  return (
    <Layout variant="neutral" centered>
      <div data-testid="screen-questions" className="space-y-6">
        {/* Summary Card */}
        <Card>
          <CardHeader
            icon={<Brain className="w-6 h-6 text-primary-500" />}
            title="Мы поняли вашу идею так:"
            subtitle={summary}
          />
        </Card>

        {/* Context Badges */}
        {(context.industry || context.customer_type || context.geography) && (
          <div data-testid="context-badges" className="flex flex-wrap gap-2">
            {context.industry && (
              <Badge
                variant="secondary"
                className="bg-primary-50 text-primary-700 border-primary-200 px-3 py-1 text-xs font-medium"
              >
                <Building2 className="w-3 h-3 mr-1" />
                {context.industry}
              </Badge>
            )}
            {context.customer_type && (
              <Badge
                variant="secondary"
                className="bg-accent-400/10 text-accent-700 border-accent-400/30 px-3 py-1 text-xs font-medium"
              >
                <Users className="w-3 h-3 mr-1" />
                {context.customer_type.toUpperCase()}
              </Badge>
            )}
            {context.geography && (
              <Badge
                variant="secondary"
                className="bg-success-50 text-success-700 border-success-200 px-3 py-1 text-xs font-medium"
              >
                <Globe className="w-3 h-3 mr-1" />
                {context.geography}
              </Badge>
            )}
          </div>
        )}

        {/* Questions */}
        {questions.map((q) => (
          <Card key={q.field}>
            <p className="font-medium text-neutral-900 mb-3">{q.question}</p>
            <div className="flex flex-wrap gap-2">
              {q.options.map((option) => (
                <button
                  key={option}
                  onClick={() => onAnswer(q.field, option)}
                  className={`px-4 py-2 rounded-xl text-sm font-medium transition-colors cursor-pointer ${
                    answers[q.field] === option
                      ? "bg-primary-600 text-white"
                      : "bg-neutral-100 text-neutral-700 hover:bg-neutral-200"
                  }`}
                >
                  {option}
                </button>
              ))}
            </div>
          </Card>
        ))}

        {/* Action Button */}
        <Button
          variant="primary"
          size="md"
          fullWidth
          loading={startingResearch}
          icon={!startingResearch ? <Play className="w-5 h-5" /> : undefined}
          onClick={handleStartResearch}
          disabled={
            startingResearch ||
            (questions.length > 0 &&
            questions.some((q) => !answers[q.field]))
          }
        >
          {startingResearch
            ? "Запускаем исследование..."
            : questions.length === 0
              ? "Всё верно, начать анализ"
              : "Начать анализ"}
        </Button>
      </div>
    </Layout>
  );
}
