from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MarketName = Literal["moneyline", "spread", "total"]


class SpreadMarket(BaseModel):
    home_line: float
    home_odds: int
    away_line: float
    away_odds: int


class MoneylineMarket(BaseModel):
    home_odds: int
    away_odds: int


class TotalMarket(BaseModel):
    line: float
    over_odds: int
    under_odds: int


class Markets(BaseModel):
    spread: SpreadMarket | None = None
    moneyline: MoneylineMarket | None = None
    total: TotalMarket | None = None


class OddsRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    game_id: str
    sport: str
    home_team: str
    away_team: str
    commence_time: datetime
    sportsbook: str
    markets: Markets
    last_updated: datetime


class OddsDataset(BaseModel):
    model_config = ConfigDict(extra="ignore")

    description: str
    generated: datetime
    notes: list[str] = Field(default_factory=list)
    odds: list[OddsRecord]
