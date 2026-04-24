from __future__ import annotations

from pathlib import Path
from typing import Any

from betstamp_agent.server import (
    _history_response,
    _persist_betstamp_artifacts,
    _save_values_if_present,
    _thread_response,
)
from betstamp_agent.tools import get_market_snapshot


def test_domain_tool_is_registered_with_expected_name() -> None:
    assert get_market_snapshot.name == "get_market_snapshot"
    assert "deterministic" in get_market_snapshot.description.lower()


def test_prompt_requires_snapshot_before_briefing() -> None:
    prompt = Path("src/betstamp_agent/app/PROMPT.md").read_text(encoding="utf-8")

    assert "use `get_market_snapshot()` first" in prompt
    assert "Do not invent additional business tools" in prompt
    assert "Do not inspect the raw source records" in prompt
    assert "Use the existing thread state first" in prompt
    assert "runtime saves the displayed briefing" in prompt
    assert "Do not mention that files were saved" in prompt
    assert "Do not call it a dataset, sample, or demo" in prompt
    assert "Never assume a specific league or sport" in prompt
    assert "configured odds source may cover any sport" in prompt.lower()
    assert "Do not restate every event" in prompt
    assert "Rank anomalies and opportunities by actionability" in prompt
    assert "Do not invoke outside reputation" in prompt
    assert "Treat `get_market_snapshot()` output as authoritative" in prompt
    assert "preserve the distinction between raw odds" in prompt
    assert "Do not say an opportunity is live" in prompt
    assert "compact bullets" not in prompt
    assert "markdown tables" not in prompt
    assert "Executive Read" not in prompt
    assert "one compact ranked line" not in prompt
    assert "10 NBA games" not in prompt
    assert "tool-computed median view" in prompt
    assert "distinguish hold, underround, and stake ROI" in prompt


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


def test_runtime_persists_latest_snapshot_and_briefing_memory(monkeypatch: Any) -> None:
    class FakeStore:
        def __init__(self) -> None:
            self.writes: dict[tuple[tuple[str, ...], str], dict[str, Any]] = {}

        def put(self, namespace: tuple[str, ...], key: str, value: dict[str, Any]) -> None:
            self.writes[(namespace, key)] = value

    store = FakeStore()
    monkeypatch.setattr("betstamp_agent.server.get_runtime_backend", lambda: (None, store))

    artifacts = _persist_betstamp_artifacts(
        {
            "messages": [
                {"type": "human", "content": "Generate today's market briefing."},
                {"type": "tool", "content": "BETSTAMP MARKET SNAPSHOT\nScope: 10 games."},
                {"type": "ai", "content": "# Betstamp Market Briefing\nUseful analysis."},
            ]
        }
    )

    snapshot = store.writes[(("filesystem",), "/betstamp/latest-snapshot.md")]
    briefing = store.writes[(("filesystem",), "/betstamp/latest-briefing.md")]

    assert snapshot["content"][0] == "BETSTAMP MARKET SNAPSHOT"
    assert briefing["content"][0] == "# Betstamp Market Briefing"
    assert artifacts["latest_snapshot_path"] == "/artifacts/betstamp/latest-snapshot.md"
    assert artifacts["latest_briefing_path"] == "/artifacts/betstamp/latest-briefing.md"


def test_stream_save_skips_deleted_thread(monkeypatch: Any) -> None:
    from fastapi import HTTPException

    def missing_thread(*_: Any, **__: Any) -> dict[str, Any]:
        raise HTTPException(status_code=404, detail="Thread not found")

    monkeypatch.setattr("betstamp_agent.server._save_values", missing_thread)

    assert _save_values_if_present("deleted-thread", {"messages": []}, "idle") is None
