# IDea Validator

Instant startup idea validation powered by AI research agents.

Enter your idea in 1-2 sentences, answer a few smart clarifying questions, and get a comprehensive research report in ~60 seconds.

## What it does

- **Smart Questions** -- AI analyzes your idea and asks targeted clarifying questions instead of generic forms
- **3 Parallel Research Agents** -- Competitor analysis, market sizing, and user voice research run simultaneously
- **Real Data, Not Generic AI** -- Searches DuckDuckGo, Reddit, HackerNews for actual market intelligence
- **Visual Report Dashboard** -- Score 0-100, competitor cards, TAM/SAM/SOM breakdown, risk analysis, recommendations

## Research Agents

| Agent | What it finds | Data sources |
|-------|--------------|--------------|
| Competitor Scout | 5-8 niche competitors with pricing, strengths, weaknesses | DuckDuckGo Search |
| Market Analyst | Market size (TAM/SAM/SOM), growth stage, CAGR | DuckDuckGo News |
| User Voice | Real user pain points, feature requests, discussions | Reddit RSS, HN Algolia API |

All three agents run in parallel. Results are synthesized by Claude into a structured report.

## Tech Stack

**Frontend:** React 18 + Vite + TypeScript + Tailwind CSS + shadcn/ui + Recharts

**Backend:** Python 3.11 + FastAPI + asyncio + SSE streaming

**AI:** Claude API (Anthropic) for analysis and synthesis

**Search:** DuckDuckGo (free, no API key), Reddit RSS, HackerNews Algolia API

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Anthropic API key ([get one here](https://console.anthropic.com/))

### Setup

```bash
# Backend
cd backend
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 9080

# Frontend (in another terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## How it was built

This project was built by a team of AI agents using [AutoForge](https://github.com/AutoForgeAI/autoforge) -- an interface on top of Claude Code CLI + Agent SDK that auto-splits a specification into features with a dependency graph and orchestrates agent teams.

- **68 features** auto-generated from a single specification
- **~6-8 hours** from spec to working prototype
- **1 manual fix** (port + API key)

## Project Structure

```
IdeaValidator/
  backend/
    app/
      main.py              # FastAPI app, API endpoints, SSE streaming
      config.py            # Environment configuration
      services/
        llm_service.py     # Claude API integration
        search_service.py  # DuckDuckGo search
        reddit_service.py  # Reddit RSS parsing
        hn_service.py      # HackerNews Algolia API
        orchestrator.py    # Parallel research orchestration
    .env.example
    requirements.txt
  frontend/
    src/
      components/          # React UI components (report cards, layout)
      lib/                 # API client, types
      App.tsx              # Main app with step wizard
```

## License

MIT -- see [LICENSE](LICENSE)
