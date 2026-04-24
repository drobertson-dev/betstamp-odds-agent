from __future__ import annotations

from typing import Annotated

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from betstamp_agent.domain.models import MarketName
from betstamp_agent.domain.snapshot import build_market_snapshot


class MarketSnapshotInput(BaseModel):
    game_ids: list[str] | None = Field(
        default=None,
        description="Optional exact game_id filters. Omit to analyze every game in the sample dataset.",
    )
    team_query: str | None = Field(
        default=None,
        description="Optional case-insensitive team name search, such as 'Knicks' or 'Boston'.",
    )
    markets: list[MarketName] | None = Field(
        default=None,
        description="Optional market filters. Defaults to moneyline, spread, and total.",
    )
    sportsbooks: list[str] | None = Field(
        default=None,
        description="Optional sportsbook filters. Omit to compare every sportsbook in scope.",
    )
    stale_minutes: int = Field(
        default=120,
        ge=1,
        description="Flag rows this many minutes behind the freshest line in the same game.",
    )
    price_outlier_probability_delta: float = Field(
        default=0.08,
        ge=0.01,
        le=0.5,
        description="Flag moneyline prices this far from consensus no-vig probability.",
    )
    line_outlier_points: float = Field(
        default=2.0,
        ge=0.5,
        description="Flag spread/total lines this many points from consensus.",
    )


@tool(args_schema=MarketSnapshotInput)
def get_market_snapshot(
    game_ids: list[str] | None = None,
    team_query: str | None = None,
    markets: list[MarketName] | None = None,
    sportsbooks: list[str] | None = None,
    stale_minutes: Annotated[int, "Minutes behind market freshness threshold"] = 120,
    price_outlier_probability_delta: Annotated[float, "No-vig probability outlier threshold"] = 0.08,
    line_outlier_points: Annotated[float, "Spread/total line outlier threshold"] = 2.0,
) -> dict:
    """Return a deterministic normalized odds-market snapshot for Betstamp analysis.

    Use this before generating briefings or answering detailed market follow-ups. The tool
    performs the odds math; the agent should interpret, rank, and explain the results.
    """

    return build_market_snapshot(
        game_ids=game_ids,
        team_query=team_query,
        markets=markets,
        sportsbooks=sportsbooks,
        stale_minutes=stale_minutes,
        price_outlier_probability_delta=price_outlier_probability_delta,
        line_outlier_points=line_outlier_points,
    )
