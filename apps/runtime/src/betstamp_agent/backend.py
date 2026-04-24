from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from deepagents.backends import (
    CompositeBackend,
    FilesystemBackend,
    StateBackend,
    StoreBackend,
)
from deepagents.backends.local_shell import LocalShellBackend
from deepagents.backends.protocol import BackendProtocol
from langchain.tools import ToolRuntime
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

from betstamp_agent.persistent_store import PostgresStore, file_value
from betstamp_agent.settings import settings

BackendFactory = Callable[[ToolRuntime], BackendProtocol]


def build_runtime_backend(project_root: Path) -> tuple[BackendFactory, BaseStore | None]:
    """Build a local, Docker-friendly backend for DeepAgents.

    The reference runtime used GCS-mounted paths and GCP shell tooling. For this take-home
    the writable workspace is a Docker volume and store-backed paths come from LangGraph.
    """

    project_root = project_root.resolve()

    def _backend(runtime: ToolRuntime) -> BackendProtocol:
        if settings.dev_mode:
            default_backend = FilesystemBackend(root_dir=str(project_root), virtual_mode=True)
        else:
            default_backend = LocalShellBackend(root_dir=settings.workspace_root, inherit_env=True)

        if getattr(runtime, "store", None) is None:
            return default_backend

        return CompositeBackend(
            default=default_backend,
            routes={
                "/memories/": StoreBackend(runtime),
                "/artifacts/": StoreBackend(runtime),
                "/conversation_history/": StateBackend(runtime),
            },
        )

    store: BaseStore | None = InMemoryStore() if settings.dev_mode else PostgresStore(settings.database_uri)
    _seed_store_memory(store)
    return _backend, store


def _seed_store_memory(store: BaseStore | None) -> None:
    if store is None:
        return

    existing = store.get(("filesystem",), "/betstamp-operator.md")
    if existing is None:
        store.put(
            ("filesystem",),
            "/betstamp-operator.md",
            file_value(
                "\n".join(
                    [
                        "# Betstamp Operator Memory",
                        "",
                        "- Treat `/artifacts/betstamp/latest-snapshot.md` as the latest deterministic market substrate.",
                        "- Treat `/artifacts/betstamp/latest-briefing.md` as the latest generated daily brief.",
                        "- For follow-up questions, read those artifacts before recomputing a broad snapshot.",
                        "- Use the execution environment only as an escape hatch for deeper inspection, calculations, or quick scripts.",
                    ]
                )
            ),
        )
