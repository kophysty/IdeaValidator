import { Component, type ReactNode, type ErrorInfo } from "react";
import { AlertTriangle, RefreshCw, Home } from "lucide-react";
import { Layout } from "./Layout";
import { Card } from "./Card";
import { Heading, Text } from "./Typography";
import { Button } from "./Button";

// ---------------------------------------------------------------------------
// Error Boundary Component
// ---------------------------------------------------------------------------

interface ErrorBoundaryProps {
  /** Child content to render */
  children: ReactNode;
  /** Callback to reset to the initial app state */
  onReset?: () => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

/**
 * React Error Boundary — catches unhandled rendering errors in child components.
 *
 * Displays a friendly Russian error message with options to retry (re-render)
 * or start over (reset the app state completely).
 *
 * This ensures no unhandled exceptions result in a blank white screen.
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error("[ErrorBoundary] Uncaught rendering error:", error, errorInfo);
  }

  handleRetry = () => {
    this.setState({ hasError: false, error: null });
  };

  handleReset = () => {
    this.setState({ hasError: false, error: null });
    this.props.onReset?.();
  };

  render() {
    if (this.state.hasError) {
      return (
        <Layout variant="neutral" centered>
          <Card variant="danger" padding="lg" data-testid="error-boundary">
            <div className="flex flex-col items-center text-center space-y-4">
              <AlertTriangle className="w-12 h-12 text-danger-500" />
              <Heading level={2}>
                Что-то пошло не так
              </Heading>
              <Text variant="muted">
                Произошла непредвиденная ошибка при отображении страницы.
                Попробуйте обновить или начните анализ заново.
              </Text>
              {this.state.error && (
                <div className="w-full bg-danger-50 border border-danger-200 rounded-lg p-3 text-left">
                  <Text variant="small" className="text-danger-600 font-mono break-all">
                    {this.state.error.message}
                  </Text>
                </div>
              )}
              <div className="flex gap-3 pt-2">
                <Button
                  variant="secondary"
                  size="md"
                  icon={<RefreshCw className="w-4 h-4" />}
                  onClick={this.handleRetry}
                  data-testid="error-retry-button"
                >
                  Попробовать снова
                </Button>
                <Button
                  variant="primary"
                  size="md"
                  icon={<Home className="w-4 h-4" />}
                  onClick={this.handleReset}
                  data-testid="error-start-over-button"
                >
                  Начать заново
                </Button>
              </div>
            </div>
          </Card>
        </Layout>
      );
    }

    return this.props.children;
  }
}
