from __future__ import annotations

from pathlib import Path
from typing import cast

from deepagents import create_deep_agent
from langchain.agents.middleware import AgentMiddleware

from betstamp_agent.configuration import RuntimeContext
from betstamp_agent.runtime_factory import get_runtime_backend
from betstamp_agent.settings import settings
from betstamp_agent.tools import get_market_snapshot

PROMPT_PATH = Path(__file__).resolve().parent / "PROMPT.md"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

backend_factory, store = get_runtime_backend()

agent = create_deep_agent(
    name="agent",
    model=settings.agent_model,
    tools=[get_market_snapshot],
    system_prompt=SYSTEM_PROMPT,
    context_schema=RuntimeContext,
    backend=backend_factory,
    store=store,
    memory=[
        "/memories/betstamp-operator.md",
        "/artifacts/betstamp/latest-snapshot.md",
        "/artifacts/betstamp/latest-briefing.md",
    ],
    middleware=cast(list[AgentMiddleware], []),
)
