# AI Mark Six Toolkit

Web-based Hong Kong Mark Six analysis app focused on:
- rule-accurate ticket math,
- statistically grounded analytics,
- and plain-language AI explanations.

The UI supports **English** and **Traditional Chinese (Hong Kong)** with a one-click language toggle.

## What This App Can Do

### 1) Ticket Calculation (Rule-Accurate)
- Supports `Single`, `Multiple`, and `Banker` entries.
- Calculates:
  - line count,
  - cost per draw,
  - total cost with consecutive draws.
- Enforces valid number ranges and constraints.
- Supports full unit and partial unit logic according to implemented rules.

### 2) Historical Data Collection
- Collects Mark Six history across multiple pages from Lottolyzer summary view.
- Normalizes records with fields including:
  - `Draw`, `Date`, `Winning No.`, `Extra`, `From Last`,
  - `Sum`, `Average`, `Low/High`, `Odd/Even`,
  - `1-10`, `11-20`, `21-30`, `31-40`, `41-50`.

### 3) Statistical Analytics
- Frequency analysis.
- Omission (missing-draw) analysis.
- Odd/Even distribution with theoretical baseline.
- Sum distribution.
- Hypergeometric hit baseline (`E[hits]` and distribution).
- Record-level summary from table fields (`Extra`, `From Last`, zone buckets, etc.).

### 4) Strategy Backtesting
- Baseline strategies:
  - `frequency`
  - `omission`
- Rolling-window backtests without look-ahead leakage.
- Outputs rounds and average hit performance.
- Uses official collected draw history with user-selected lookback size.

### 5) AI Insights
- Integrates OpenRouter models (e.g. Gemini / Claude options).
- Produces **plain-language bulletpoint** explanations.
- Uses both:
  - selected local analysis window, and
  - full-history context (when available).

### 6) User-Controlled History Window
- In AI Insights, users can set draw count by:
  - slider,
  - number input,
  - all-draws toggle.
- Strategy Lab also supports the same official-data draw window control.

## Core Algorithms and Methods

### Combinatorics
- Multiple entry line count: `C(n, 6)`
- Banker entry line count: `C(legs, 6 - bankers)`

### Cost Model
- `total_cost = line_count * stake_per_line * consecutive_draws`

### Probability Baseline
- Hit distribution modeled with hypergeometric probabilities.
- Expected hits for 6-number ticket under random draw baseline are derived mathematically.

### Distribution and Consistency Checks
- Odd/Even and Low/High ratios aggregated from draws.
- Zone bucket totals/averages for `1-10 ... 41-50`.
- Consistency checks compare reported table ratios against reconstructed values from winning numbers.

## Project Layout

- `backend/main.py` - API entrypoint
- `backend/core/` - rules, combinatorics, analytics, strategy, AI, history context
- `backend/schemas.py` - request/response models
- `frontend/` - dashboard, ticket builder, strategy lab, AI insights
- `scripts/ingest_draws_text.py` - draw text ingestion pipeline
- `scripts/fetch_lottolyzer_history.py` - paged Mark Six history collector
- `scripts/build_related_from_lottolyzer.py` - derived analytics builder
- `docs/rules_marksix.md` - paraphrased Mark Six rule reference
- `docs/modeling_assumptions.md` - assumptions and AI guardrails

## Architecture Diagram

```mermaid
flowchart LR
  user[User Browser]
  frontend[Frontend UI\nDashboard / Ticket / Strategy / Insights]
  api[FastAPI Backend\nbackend/main.py]
  rules[Rules & Combinatorics\ncore/rules.py + core/combinatorics.py]
  analytics[Analytics & Backtest\ncore/analytics.py + core/strategy.py + core/record_analytics.py]
  history[History Data\nlottolyzer_mark_six_history.json]
  derived[Derived Data\nlottolyzer_related_data.json]
  ai[AI Layer\ncore/ai_service.py (OpenRouter)]

  user --> frontend
  frontend --> api
  api --> rules
  api --> analytics
  analytics --> history
  analytics --> derived
  api --> ai
  ai --> api
  api --> frontend
```

Data flow summary:
- Frontend sends calculation/analysis requests to backend APIs.
- Backend computes deterministic ticket math and statistical metrics.
- History scripts feed raw and derived JSON datasets used by analytics.
- AI layer receives computed context and returns bulletpoint explanations.

## Quick Start

1. Create virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Start backend API:
   ```bash
   uvicorn backend.main:app --reload
   ```

3. Start frontend static server:
   ```bash
   python3 -m http.server 5500 -d frontend
   ```

4. Open:
   - `http://127.0.0.1:5500/index.html`

## Sharing the app (friends abroad, you host)

To let others use the app while it runs on your computer:

1. **Start the app in “single URL” mode** (backend serves the frontend):
   ```bash
   cd /path/to/ai_marksix
   source .venv/bin/activate
   uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```
   Open **http://localhost:8000** yourself to confirm the app and API work.

2. **Expose your machine with a tunnel** (pick one):
   - **ngrok** (free tier): install from [ngrok.com](https://ngrok.com), then:
     ```bash
     ngrok http 8000
     ```
   - **Cloudflare Tunnel** (free): install `cloudflared`, then:
     ```bash
     cloudflared tunnel --url http://localhost:8000
     ```

3. **Share the tunnel URL** (e.g. `https://abc123.ngrok-free.app`) with friends. They open that link in a browser; no install needed. Your computer must stay on and the terminal running.

**Notes:** Your `.env` (e.g. OPENROUTER_API_KEY) stays on your machine; friends use your backend. For long-term or many users, consider deploying to a VPS or cloud instead of your PC.

## Data Pipeline

### Fetch full history
```bash
python scripts/fetch_lottolyzer_history.py \
  --output data/history/lottolyzer_mark_six_history.json
```

Optional:
- `--max-pages 3` (quick sample)
- `--per-page 50`
- `--sleep-sec 0.2`

### Build derived analytics
```bash
python scripts/build_related_from_lottolyzer.py \
  --input data/history/lottolyzer_mark_six_history.json \
  --output data/derived/lottolyzer_related_data.json
```

## API Endpoints

- `POST /api/v1/ticket/calculate`
- `POST /api/v1/history/parse`
- `GET /api/v1/history/lottolyzer/context`
- `POST /api/v1/history/lottolyzer/auto-update`
- `GET /api/v1/chance-table`
- `POST /api/v1/chance-table/query`
- `POST /api/v1/analytics/frequency`
- `POST /api/v1/analytics/omission`
- `POST /api/v1/analytics/odd-even`
- `POST /api/v1/analytics/sum-distribution`
- `POST /api/v1/analytics/hit-baseline`
- `POST /api/v1/analytics/record-summary`
- `POST /api/v1/strategy/backtest`
- `POST /api/v1/ai/explain`

History context supports draw window limits:
- `GET /api/v1/history/lottolyzer/context?draw_limit=5`
- `GET /api/v1/history/lottolyzer/context?draw_limit=30`
- `GET /api/v1/history/lottolyzer/context?draw_limit=100`
- omit `draw_limit` for all records

Latest draw auto-update:
- `POST /api/v1/history/lottolyzer/auto-update?pages=3`

## OpenRouter AI Setup

The backend needs `OPENROUTER_API_KEY` for AI features (推薦號碼, 玄學推薦). Get a key at [openrouter.ai](https://openrouter.ai) → Keys.

**Option A – use a `.env` file (recommended):**

1. Copy the example file: `cp .env.example .env`
2. Edit `.env` and set your key: `OPENROUTER_API_KEY=sk-or-v1-xxxx`
3. Start the backend as usual; it will load `.env` automatically.

**Option B – set in the terminal before starting the backend:**

```bash
export OPENROUTER_API_KEY="sk-or-v1-your-key"
uvicorn backend.main:app --reload
```

Model selection is controlled by the UI dropdown in Insights.
The UI can request models such as:
- `google/gemini-3-flash-preview`
- `anthropic/claude-opus-4.6`

AI responses are returned in bulletpoint style and designed for plain-language readability.

## Responsible Use

This project is for analysis and educational use only.  
Lottery outcomes are random and no strategy guarantees a win.
