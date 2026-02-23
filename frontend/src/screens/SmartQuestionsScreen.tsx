import type { ContextData, UserAnswers } from "../types";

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
    <div data-testid="screen-questions" className="min-h-screen flex items-center justify-center bg-neutral-50">
      <div className="max-w-2xl w-full mx-4 space-y-6">
        {/* Summary Card */}
        <div className="bg-white rounded-2xl shadow-sm border border-neutral-200 p-6">
          <div className="flex items-start gap-3">
            <span className="text-2xl">🧠</span>
            <div>
              <h2 className="font-bold text-neutral-900 mb-1">Мы поняли вашу идею так:</h2>
              <p className="text-neutral-700">{summary}</p>
            </div>
          </div>
        </div>

        {/* Context Badges */}
        <div className="flex flex-wrap gap-2">
          {context.industry && (
            <span className="inline-flex items-center rounded-full bg-primary-50 px-3 py-1 text-xs font-medium text-primary-700">
              {context.industry}
            </span>
          )}
          {context.customer_type && (
            <span className="inline-flex items-center rounded-full bg-accent-400/10 px-3 py-1 text-xs font-medium text-accent-700">
              {context.customer_type.toUpperCase()}
            </span>
          )}
          {context.geography && (
            <span className="inline-flex items-center rounded-full bg-success-50 px-3 py-1 text-xs font-medium text-success-700">
              {context.geography}
            </span>
          )}
        </div>

        {/* Questions */}
        {questions.map((q) => (
          <div key={q.field} className="bg-white rounded-2xl shadow-sm border border-neutral-200 p-6">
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
          </div>
        ))}

        {/* Action Button */}
        <button
          onClick={onStartResearch}
          className="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium py-3 px-6 rounded-xl transition-colors cursor-pointer"
        >
          {questions.length === 0 ? "Всё верно, начать анализ" : "Начать анализ"}
        </button>
      </div>
    </div>
  );
}
