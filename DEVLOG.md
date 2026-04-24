# DEVLOG

Updated: 2026-04-24

## AI Collaboration

I used Codex as the main implementation assistant. The useful delegation was structural and mechanical: repo inspection, carrying over the right pieces of the Waymark runtime/UI, writing repeatable tests, and keeping the Docker deployment path coherent.

What I kept human-directed:

- The architecture decision to use one domain snapshot tool instead of many narrow betting tools.
- The deterministic/agentic boundary.
- The VPS deployment requirement: Caddy public entrypoint, internal runtime/database services, named volumes.
- The product priority: impress with agent design and correct math, not frontend chrome.

What AI initially got wrong or had to correct:

- `uv` selected Python 3.14, but a LangGraph dependency using PyO3 did not support it. The runtime now pins `>=3.13,<3.14`, matching the Python 3.13 Docker image.
- The copied UI included `.agents/ref_docs`, so Vitest tried to run LangGraph reference tests. The copied reference tree was removed and the Vitest include/exclude config now scopes tests to this app.
- The original UI had a generic assistant setup screen. The demo now defaults to the `agent` graph; a blank thread preloads and selects a briefing prompt while the rest of the UI stays as normal chat.
- Docker only reads `.env` values when containers are created. After adding provider keys, the runtime/web containers need to be recreated. If the Postgres password changes after the volume exists, the local demo volume needs to be reset or the DB password must be migrated manually.
- The official LangGraph API container requires LangGraph Cloud/LangSmith licensing for its Postgres runtime. I replaced it with a small open-source FastAPI compatibility runtime that exposes only the thread/history/run endpoints this demo UI needs.
- The first custom `/runs/stream` endpoint buffered `ainvoke()` and only returned at the end. It now uses LangGraph `astream()` and sends incremental NDJSON events through the Nuxt websocket bridge.
- The first compact snapshot overcorrected and omitted too much broad-brief context. The default tool output now includes all 10 game consensus rows, no-vig fair odds, exact stale timestamps, compact arbitrage/value facts, sportsbook rankings, and math/confidence notes while staying small enough for the model context.
- The first tool-call toggle fix was incomplete: the switch was bound to `checked`, but the UI component uses `modelValue`, and unknown tool-result content blocks could still fall through to the raw JSON renderer. The toggle now uses the correct binding and shared tool-visibility filtering.
- Deleting a test thread while a stream was finalizing exposed a post-response 404 path. The runtime now treats a missing thread during final persistence as a graceful cancellation/deletion instead of surfacing a 500 in the stream logs.
- Broad tool outputs initially made the model spend too many tokens and encouraged it to inspect raw data. The snapshot tool now returns compact text by default, supports scoped arguments, and separates generated timestamps from line timestamps.
- Prompt tuning briefly overcorrected into telling the model to avoid tables. That was removed; the UI now handles wide tables and long tool traces while the prompt stays focused on factual grounding.
- The delete-thread confirmation started as a custom modal with a jarring hard mount/unmount. It now uses shadcn-style Dialog primitives with open/close animation.
- The briefing now starts as selected composer text instead of an automatic first run, so a reviewer can press Send or type their own prompt immediately.

## Prompt Iteration

The first prompt direction was broad: detect anomalies, analyze markets, generate a briefing, support follow-up chat.

The final agent prompt is stricter:

- Call `get_market_snapshot()` before a briefing.
- Use fixed briefing sections: Market Overview, Flagged Anomalies, Value And Arbitrage Opportunities, Sportsbook Quality Rankings, Math Notes, Unknowns And Confidence.
- Reuse thread state first, then read `/artifacts/betstamp/latest-snapshot.md` or `/artifacts/betstamp/latest-briefing.md` for older saved context when useful.
- Re-query with narrower scope only when needed.
- Do not invent extra business tools.
- Show auditable math without exposing hidden chain-of-thought.

## Key Decisions

- **One domain tool:** `get_market_snapshot()` computes deterministic market facts and returns a normalized snapshot. This keeps tool routing simple and gives the LLM room to act like an analyst.
- **Lean runtime fork:** Reused the DeepAgents/LangGraph shape from `agent_runtime`, but removed GCP, Firebase, GCS, self-deploy, image-generation pieces, and licensed hosted-runtime assumptions.
- **Docker Compose VPS target:** Caddy, Nuxt, runtime, Postgres, and Redis are enough for this demo. No MinIO/S3 clone is needed yet.
- **External LLM API:** The app stack is self-contained, but the model stays external for reasoning quality and reliable tool use.
- **Tests around seeded facts:** The sample data includes stale rows, outliers, and arbitrage. Tests lock those signals down directly.
- **Persistent agent artifacts:** DeepAgents artifact paths are backed by Postgres instead of an in-process store, so the latest generated briefing and snapshot survive container restarts. These artifacts are runtime-owned rather than manually written by the agent during a briefing.
- **Execution escape hatch:** The runtime keeps DeepAgents' built-in local file/shell tools pointed at the Docker `/workspace` volume for deeper inspection or quick calculation scripts when a follow-up truly needs it.

## Verification Log

- `uv run --python 3.13 --extra dev pytest -q` in `apps/runtime`: 24 passed.
- `uv run --python 3.13 --extra dev ruff check src tests`: passed.
- `pnpm --dir apps/web test -- --run`: 7 passed.
- `pnpm --dir apps/web build`: passed.
- `docker compose config`: passed.
- `docker compose build runtime web`: passed.
- `docker compose up -d postgres redis runtime web caddy`: services healthy.
- Caddy smoke through `http://localhost`: reached Nuxt.

## Future Improvements

- Add a live odds API adapter behind the same snapshot interface.
- Add optional MinIO only if generated report artifacts or uploaded datasets become product requirements.
- Add a richer trace panel that summarizes tool calls separately from the chat transcript.
- Add Playwright smoke tests against the running Compose stack.
- Add a JSON export for each generated briefing so analysts can archive daily runs.
