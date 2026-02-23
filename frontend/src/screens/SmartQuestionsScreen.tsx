import { Brain, Play } from "lucide-react";
import type { ContextData, UserAnswers } from "../types";
import { Layout } from "../components/Layout";
import { Card, CardHeader } from "../components/Card";
import { Badge } from "../components/Typography";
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
        <div className="flex flex-wrap gap-2">
          {context.industry && (
            <Badge color="primary">{context.industry}</Badge>
          )}
          {context.customer_type && (
            <Badge color="accent">{context.customer_type.toUpperCase()}</Badge>
          )}
          {context.geography && (
            <Badge color="success">{context.geography}</Badge>
          )}
        </div>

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
          icon={<Play className="w-5 h-5" />}
          onClick={onStartResearch}
          disabled={
            questions.length > 0 &&
            questions.some((q) => !answers[q.field])
          }
        >
          {questions.length === 0 ? "Всё верно, начать анализ" : "Начать анализ"}
        </Button>
      </div>
    </Layout>
  );
}
