from __future__ import annotations

from pathlib import Path
from typing import ClassVar

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class RuntimeSettings(BaseSettings):
    service_name: str = Field(default="betstamp-odds-agent", alias="RUNTIME_SERVICE_NAME")
    agent_model: str = Field(
        default="anthropic:claude-sonnet-4-5-20250929",
        alias="DEFAULT_AGENT_MODEL",
    )
    workspace_root: str = Field(default="/workspace", alias="WORKSPACE_ROOT")
    odds_data_path: str | None = Field(default=None, alias="ODDS_DATA_PATH")
    database_uri: str = Field(
        default="postgresql://langgraph:langgraph@postgres:5432/langgraph",
        alias="DATABASE_URI",
    )
    redis_uri: str | None = Field(default=None, alias="REDIS_URI")
    dev_mode: bool = Field(default=False, alias="DEV_MODE")

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        env_ignore_empty=True,
        extra="ignore",
    )

    @property
    def resolved_odds_data_path(self) -> Path:
        if self.odds_data_path:
            return Path(self.odds_data_path).expanduser().resolve()
        return Path(__file__).resolve().parents[2] / "data" / "sample_odds_data.json"


settings = RuntimeSettings()
