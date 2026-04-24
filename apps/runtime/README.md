# Betstamp Odds Agent Runtime

Open-source FastAPI runtime for the Betstamp odds agent. It exposes the minimal thread,
history, and run endpoints used by the Nuxt demo UI, persists conversation state in
Postgres, and executes the DeepAgents/LangGraph agent with the single
`get_market_snapshot` domain tool.
