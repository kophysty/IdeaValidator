import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

// ---------------------------------------------------------------------------
// Global Error Handlers — catch unhandled errors and promise rejections
// ---------------------------------------------------------------------------

/**
 * Catch unhandled errors (e.g., synchronous throws not caught by React).
 * Logs to console; React ErrorBoundary handles rendering errors separately.
 */
window.addEventListener('error', (event) => {
  console.error('[Global] Необработанная ошибка:', event.error || event.message);
});

/**
 * Catch unhandled promise rejections (e.g., forgotten .catch() or missing await).
 * Prevents "Unhandled promise rejection" noise in the console.
 */
window.addEventListener('unhandledrejection', (event) => {
  console.error('[Global] Необработанное отклонение промиса:', event.reason);
  // Prevent the default browser behavior (console error + possible alert)
  event.preventDefault();
});

// ---------------------------------------------------------------------------
// Mount React app
// ---------------------------------------------------------------------------

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
