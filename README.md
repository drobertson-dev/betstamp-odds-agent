# Betstamp Odds Agent

AI-powered odds agent for the Betstamp take-home. The app ingests the provided sample odds data, computes deterministic market facts with one domain tool, and uses a DeepAgents/LangGraph agent to generate a daily briefing and answer grounded follow-up questions.

## Architecture

- `apps/runtime`: Python 3.13 FastAPI runtime that invokes the DeepAgents/LangGraph agent and persists demo threads in Postgres.
- `apps/runtime/src/betstamp_agent/tools/market_snapshot.py`: the single domain tool, `get_market_snapshot()`.
- `apps/runtime/src/betstamp_agent/domain`: typed odds loading, odds math, anomaly detection, best-price logic, vig/no-vig, arbitrage, and sportsbook quality scoring.
- `apps/runtime/src/betstamp_agent/persistent_store.py`: Postgres-backed LangGraph store used for DeepAgents memory and briefing artifacts.
- `apps/web`: Nuxt/Vue chat UI adapted from the Waymark LangGraph UI.
- `docker-compose.yml`: VPS-ready stack with Caddy, Nuxt, the odds-agent runtime, Postgres, and Redis.

The key design choice is intentionally narrow: one strong domain snapshot tool gives the model a reliable market substrate without turning the project into a fake tool zoo. The LLM handles analyst judgment, briefing structure, explanation, and follow-up dialogue.

## Eval Pack

The repo includes a lightweight eval pack in `evals/`:

- `core-market-qa.jsonl`: curated prompts with expected facts and red flags
- `scorecard.md`: 100-point manual rubric for a briefing/follow-up run

This is intentionally not a full LLM-as-judge harness. The eval pack gives a
reviewer a concrete way to check output quality while keeping the demo stack
simple and cheap to run. Runtime tests validate the eval file shape so the cases
stay usable.

## What The Agent Does

The `get_market_snapshot()` tool returns:

- requested scope and games in scope
- consensus moneyline/spread/total views
- stale-line candidates
- outlier candidates
- best available prices and lines
- vig and no-vig probabilities/fair odds
- moneyline arbitrage candidates
- sportsbook quality rankings
- missing-data and confidence warnings

The agent prompt requires a tool call before a daily briefing. The runtime saves the latest snapshot and generated briefing into DeepAgents artifact paths after the response is produced:

- `/artifacts/betstamp/latest-snapshot.md`
- `/artifacts/betstamp/latest-briefing.md`

Follow-up chat answers from saved thread state when possible. If a later turn needs older context, the agent can read these artifact paths instead of recomputing a broad snapshot. The artifacts are not injected into every prompt, and the agent is instructed not to write them manually. DeepAgents also provides the local `/workspace` execution environment through its built-in file and shell tools as an escape hatch for deeper inspection.

## Local Setup

Copy the environment template:

```bash
cp .env.example .env
```

Set at least:

```bash
DEMO_PASSWORD=your-demo-password
DEFAULT_AGENT_MODEL=anthropic:claude-opus-4-6
ANTHROPIC_API_KEY=...
```

Run the full stack:

```bash
docker compose up --build
```

Open `http://localhost` and log in with `DEMO_PASSWORD`. A blank thread preloads a market briefing prompt in the composer; press Send to run it, or replace the selected text with a custom question. Follow-up questions use the same chat surface.

## VPS Deploy

1. Install Docker and Docker Compose on the VPS.
2. Point your DNS record at the VPS.
3. Copy the repo to the VPS.
4. Create `.env` from `.env.example`.
5. Set `APP_DOMAIN=your.domain.com`, `DEMO_PASSWORD`, and your LLM API key.
6. Start the stack:

```bash
docker compose up -d --build
```

Caddy is the only public entrypoint on ports `80` and `443`. The runtime, Postgres, and Redis stay on the internal Docker network. Persistent data lives in named Docker volumes.

## Development Commands

Runtime tests:

```bash
cd apps/runtime
uv run --python 3.13 --extra dev pytest -q
```

Frontend tests:

```bash
pnpm --dir apps/web test -- --run
```

Frontend production build:

```bash
pnpm --dir apps/web build
```

Compose validation:

```bash
pnpm run compose:config
```

Full release check:

```bash
pnpm run release:check
```

## Troubleshooting

- After changing `.env`, recreate the affected containers with `docker compose up -d --force-recreate runtime web caddy`.
- If `POSTGRES_PASSWORD` changed after the local Postgres volume was initialized, reset the demo volumes with `docker compose down -v && docker compose up -d --build`.
- The Anthropic/OpenAI key must have active billing credits; provider billing errors are surfaced back through the chat error toast.

## Current Verification

Passing locally:

- Runtime tests: `24 passed`
- Frontend tests: `7 passed`
- Nuxt production build
- `docker compose config`
- `docker compose build runtime web`
- `docker compose up -d postgres redis runtime web`
- `docker compose up -d caddy`
- Caddy smoke: `http://localhost` returns the Nuxt app.

## Notes

- The bundled sample JSON is the canonical v1 dataset.
- The stack is self-contained, but model inference uses an external provider API key.
- No S3/MinIO service is included because the v1 app only needs database, Redis, and a workspace volume. Add object storage later if generated artifacts become part of the product.
