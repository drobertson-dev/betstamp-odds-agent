from __future__ import annotations

from pathlib import Path

from betstamp_agent.tools import get_market_snapshot
from betstamp_agent.server import _history_response, _thread_response


def test_domain_tool_is_registered_with_expected_name() -> None:
    assert get_market_snapshot.name == "get_market_snapshot"
    assert "deterministic" in get_market_snapshot.description.lower()


def test_prompt_requires_snapshot_before_briefing() -> None:
    prompt = Path("src/betstamp_agent/app/PROMPT.md").read_text(encoding="utf-8")

    assert "use `get_market_snapshot()` first" in prompt
    assert "Do not invent additional business tools" in prompt
    assert "Do not inspect the raw JSON dataset" in prompt


def test_runtime_does_not_include_gcp_or_firebase_routes() -> None:
    source_root = Path("src/betstamp_agent")
    source = "\n".join(path.read_text(encoding="utf-8") for path in source_root.rglob("*.py"))

    assert "firebase" not in source.lower()
    assert "gcloud" not in source.lower()
    assert "google_cloud" not in source.lower()


def test_open_source_runtime_shapes_thread_and_history_responses() -> None:
    row = {
        "thread_id": "thread-1",
        "created_at": "2026-04-23T12:00:00+00:00",
        "updated_at": "2026-04-23T12:01:00+00:00",
        "metadata": {"graph_id": "agent"},
        "status": "idle",
        "values": {
            "messages": [
                {
                    "id": "message-1",
                    "type": "human",
                    "content": "Generate the Betstamp briefing.",
                }
            ]
        },
        "checkpoint_id": "checkpoint-1",
    }

    thread = _thread_response(row)
    history = _history_response(row)

    assert thread["thread_id"] == "thread-1"
    assert thread["extracted"]["preview"] == "Generate the Betstamp briefing."
    assert history[0]["values"]["messages"][0]["type"] == "human"
    assert history[0]["checkpoint"]["thread_id"] == "thread-1"
