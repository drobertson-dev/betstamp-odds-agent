from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from betstamp_agent.domain.models import OddsDataset, OddsRecord
from betstamp_agent.settings import settings


@lru_cache(maxsize=4)
def load_dataset(path: str | None = None) -> OddsDataset:
    data_path = Path(path).expanduser().resolve() if path else settings.resolved_odds_data_path
    with data_path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    return OddsDataset.model_validate(payload)


def records_for_scope(
    *,
    game_ids: list[str] | None = None,
    team_query: str | None = None,
    sportsbooks: list[str] | None = None,
    data_path: str | None = None,
) -> list[OddsRecord]:
    dataset = load_dataset(data_path)
    records = dataset.odds

    if game_ids:
        allowed = {game_id.lower() for game_id in game_ids}
        records = [record for record in records if record.game_id.lower() in allowed]

    if team_query:
        query = team_query.lower()
        records = [
            record
            for record in records
            if query in record.home_team.lower() or query in record.away_team.lower()
        ]

    if sportsbooks:
        allowed_books = {book.lower() for book in sportsbooks}
        records = [record for record in records if record.sportsbook.lower() in allowed_books]

    return records
