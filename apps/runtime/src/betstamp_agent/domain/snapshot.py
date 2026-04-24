from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from statistics import median
from typing import Any

from betstamp_agent.domain.loader import load_dataset, records_for_scope
from betstamp_agent.domain.math import (
    american_to_decimal_odds,
    american_to_implied_probability,
    arbitrage_hold,
    implied_probability_to_american,
    no_vig_probabilities,
    vig_for_two_way,
)
from betstamp_agent.domain.models import MarketName, OddsRecord

DEFAULT_MARKETS: tuple[MarketName, ...] = ("moneyline", "spread", "total")


def pct(value: float) -> float:
    return round(value * 100, 2)


def money(value: float) -> float:
    return round(value, 4)


def _as_iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _record_label(record: OddsRecord) -> dict[str, str]:
    return {
        "game_id": record.game_id,
        "matchup": f"{record.away_team} @ {record.home_team}",
        "sportsbook": record.sportsbook,
    }


def _group_by_game(records: list[OddsRecord]) -> dict[str, list[OddsRecord]]:
    games: dict[str, list[OddsRecord]] = defaultdict(list)
    for record in records:
        games[record.game_id].append(record)
    return dict(sorted(games.items()))


def _two_way_fact(label_a: str, odds_a: int, label_b: str, odds_b: int) -> dict[str, Any]:
    no_vig_a, no_vig_b = no_vig_probabilities(odds_a, odds_b)
    return {
        "margin_pct": pct(vig_for_two_way(odds_a, odds_b)),
        "sides": [
            {
                "side": label_a,
                "odds": odds_a,
                "implied_probability_pct": pct(american_to_implied_probability(odds_a)),
                "no_vig_probability_pct": pct(no_vig_a),
                "fair_american_odds": implied_probability_to_american(no_vig_a),
            },
            {
                "side": label_b,
                "odds": odds_b,
                "implied_probability_pct": pct(american_to_implied_probability(odds_b)),
                "no_vig_probability_pct": pct(no_vig_b),
                "fair_american_odds": implied_probability_to_american(no_vig_b),
            },
        ],
    }


def _vig_facts_for_record(record: OddsRecord, markets: set[MarketName]) -> dict[str, Any]:
    facts: dict[str, Any] = {"sportsbook": record.sportsbook}
    if "moneyline" in markets and record.markets.moneyline:
        ml = record.markets.moneyline
        facts["moneyline"] = _two_way_fact(
            record.home_team,
            ml.home_odds,
            record.away_team,
            ml.away_odds,
        )
    if "spread" in markets and record.markets.spread:
        spread = record.markets.spread
        facts["spread"] = _two_way_fact(
            f"{record.home_team} {spread.home_line:+g}",
            spread.home_odds,
            f"{record.away_team} {spread.away_line:+g}",
            spread.away_odds,
        )
    if "total" in markets and record.markets.total:
        total = record.markets.total
        facts["total"] = _two_way_fact(
            f"Over {total.line:g}",
            total.over_odds,
            f"Under {total.line:g}",
            total.under_odds,
        )
    return facts


def _consensus_for_game(records: list[OddsRecord], markets: set[MarketName]) -> dict[str, Any]:
    first = records[0]
    consensus: dict[str, Any] = {
        "game_id": first.game_id,
        "matchup": f"{first.away_team} @ {first.home_team}",
        "commence_time": _as_iso(first.commence_time),
        "sportsbooks": sorted(record.sportsbook for record in records),
    }

    if "moneyline" in markets:
        home_probs: list[float] = []
        away_probs: list[float] = []
        for record in records:
            if not record.markets.moneyline:
                continue
            ml = record.markets.moneyline
            home_prob, away_prob = no_vig_probabilities(ml.home_odds, ml.away_odds)
            home_probs.append(home_prob)
            away_probs.append(away_prob)
        if home_probs and away_probs:
            home_consensus = median(home_probs)
            away_consensus = median(away_probs)
            favorite = first.home_team if home_consensus >= away_consensus else first.away_team
            consensus["moneyline"] = {
                "favorite": favorite,
                "home_team": first.home_team,
                "away_team": first.away_team,
                "home_no_vig_probability_pct": pct(home_consensus),
                "away_no_vig_probability_pct": pct(away_consensus),
                "home_fair_american_odds": implied_probability_to_american(home_consensus),
                "away_fair_american_odds": implied_probability_to_american(away_consensus),
            }

    if "spread" in markets:
        home_lines = [record.markets.spread.home_line for record in records if record.markets.spread]
        if home_lines:
            home_line = median(home_lines)
            consensus["spread"] = {
                "consensus_home_line": home_line,
                "consensus_away_line": -home_line,
                "favorite": first.home_team if home_line < 0 else first.away_team,
            }

    if "total" in markets:
        total_lines = [record.markets.total.line for record in records if record.markets.total]
        if total_lines:
            consensus["total"] = {"consensus_total": median(total_lines)}

    return consensus


def _best_moneyline(records: list[OddsRecord]) -> list[dict[str, Any]]:
    home_records = [record for record in records if record.markets.moneyline]
    if not home_records:
        return []
    first = records[0]
    best_home = max(
        home_records,
        key=lambda record: american_to_decimal_odds(record.markets.moneyline.home_odds),  # type: ignore[union-attr]
    )
    best_away = max(
        home_records,
        key=lambda record: american_to_decimal_odds(record.markets.moneyline.away_odds),  # type: ignore[union-attr]
    )
    return [
        {
            "market": "moneyline",
            "side": first.home_team,
            "sportsbook": best_home.sportsbook,
            "odds": best_home.markets.moneyline.home_odds,  # type: ignore[union-attr]
            "decimal_odds": money(american_to_decimal_odds(best_home.markets.moneyline.home_odds)),  # type: ignore[union-attr]
        },
        {
            "market": "moneyline",
            "side": first.away_team,
            "sportsbook": best_away.sportsbook,
            "odds": best_away.markets.moneyline.away_odds,  # type: ignore[union-attr]
            "decimal_odds": money(american_to_decimal_odds(best_away.markets.moneyline.away_odds)),  # type: ignore[union-attr]
        },
    ]


def _best_spread(records: list[OddsRecord]) -> list[dict[str, Any]]:
    spread_records = [record for record in records if record.markets.spread]
    if not spread_records:
        return []
    first = records[0]
    best_home = max(
        spread_records,
        key=lambda record: (
            record.markets.spread.home_line,  # type: ignore[union-attr]
            american_to_decimal_odds(record.markets.spread.home_odds),  # type: ignore[union-attr]
        ),
    )
    best_away = max(
        spread_records,
        key=lambda record: (
            record.markets.spread.away_line,  # type: ignore[union-attr]
            american_to_decimal_odds(record.markets.spread.away_odds),  # type: ignore[union-attr]
        ),
    )
    return [
        {
            "market": "spread",
            "side": first.home_team,
            "sportsbook": best_home.sportsbook,
            "line": best_home.markets.spread.home_line,  # type: ignore[union-attr]
            "odds": best_home.markets.spread.home_odds,  # type: ignore[union-attr]
        },
        {
            "market": "spread",
            "side": first.away_team,
            "sportsbook": best_away.sportsbook,
            "line": best_away.markets.spread.away_line,  # type: ignore[union-attr]
            "odds": best_away.markets.spread.away_odds,  # type: ignore[union-attr]
        },
    ]


def _best_total(records: list[OddsRecord]) -> list[dict[str, Any]]:
    total_records = [record for record in records if record.markets.total]
    if not total_records:
        return []
    best_over = max(
        total_records,
        key=lambda record: (
            -record.markets.total.line,  # type: ignore[union-attr]
            american_to_decimal_odds(record.markets.total.over_odds),  # type: ignore[union-attr]
        ),
    )
    best_under = max(
        total_records,
        key=lambda record: (
            record.markets.total.line,  # type: ignore[union-attr]
            american_to_decimal_odds(record.markets.total.under_odds),  # type: ignore[union-attr]
        ),
    )
    return [
        {
            "market": "total",
            "side": "over",
            "sportsbook": best_over.sportsbook,
            "line": best_over.markets.total.line,  # type: ignore[union-attr]
            "odds": best_over.markets.total.over_odds,  # type: ignore[union-attr]
        },
        {
            "market": "total",
            "side": "under",
            "sportsbook": best_under.sportsbook,
            "line": best_under.markets.total.line,  # type: ignore[union-attr]
            "odds": best_under.markets.total.under_odds,  # type: ignore[union-attr]
        },
    ]


def _best_available_for_game(records: list[OddsRecord], markets: set[MarketName]) -> list[dict[str, Any]]:
    best: list[dict[str, Any]] = []
    if "moneyline" in markets:
        best.extend(_best_moneyline(records))
    if "spread" in markets:
        best.extend(_best_spread(records))
    if "total" in markets:
        best.extend(_best_total(records))
    return best


def _stale_candidates(
    games: dict[str, list[OddsRecord]],
    *,
    stale_minutes: int,
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for records in games.values():
        latest = max(record.last_updated for record in records)
        for record in records:
            lag_minutes = round((latest - record.last_updated).total_seconds() / 60, 1)
            if lag_minutes >= stale_minutes:
                candidates.append(
                    {
                        **_record_label(record),
                        "last_updated": _as_iso(record.last_updated),
                        "latest_in_game": _as_iso(latest),
                        "lag_minutes": lag_minutes,
                        "reason": f"{record.sportsbook} is {lag_minutes:g} minutes behind the freshest line for this game.",
                    }
                )
    return sorted(candidates, key=lambda item: item["lag_minutes"], reverse=True)


def _moneyline_outliers(
    records: list[OddsRecord],
    *,
    threshold: float,
) -> list[dict[str, Any]]:
    priced = [record for record in records if record.markets.moneyline]
    if len(priced) < 3:
        return []

    home_probs: list[float] = []
    away_probs: list[float] = []
    for record in priced:
        ml = record.markets.moneyline
        assert ml is not None
        home_prob, away_prob = no_vig_probabilities(ml.home_odds, ml.away_odds)
        home_probs.append(home_prob)
        away_probs.append(away_prob)

    median_home = median(home_probs)
    median_away = median(away_probs)
    first = records[0]
    outliers: list[dict[str, Any]] = []
    for record, home_prob, away_prob in zip(priced, home_probs, away_probs, strict=True):
        ml = record.markets.moneyline
        assert ml is not None
        checks = [
            ("home", first.home_team, home_prob, median_home, ml.home_odds),
            ("away", first.away_team, away_prob, median_away, ml.away_odds),
        ]
        for side, team, prob, consensus, odds in checks:
            delta = prob - consensus
            if abs(delta) >= threshold:
                outliers.append(
                    {
                        **_record_label(record),
                        "market": "moneyline",
                        "side": side,
                        "team": team,
                        "odds": odds,
                        "book_no_vig_probability_pct": pct(prob),
                        "consensus_no_vig_probability_pct": pct(consensus),
                        "delta_probability_points": pct(delta),
                        "reason": f"{record.sportsbook} prices {team} {abs(pct(delta)):g} probability points {'higher' if delta > 0 else 'lower'} than consensus.",
                    }
                )
    return outliers


def _line_outliers(
    records: list[OddsRecord],
    *,
    threshold: float,
    markets: set[MarketName],
) -> list[dict[str, Any]]:
    outliers: list[dict[str, Any]] = []

    if "spread" in markets:
        spread_records = [record for record in records if record.markets.spread]
        if len(spread_records) >= 3:
            consensus = median(record.markets.spread.home_line for record in spread_records if record.markets.spread)
            for record in spread_records:
                spread = record.markets.spread
                assert spread is not None
                delta = spread.home_line - consensus
                if abs(delta) >= threshold:
                    outliers.append(
                        {
                            **_record_label(record),
                            "market": "spread",
                            "side": "home",
                            "line": spread.home_line,
                            "consensus_line": consensus,
                            "delta_points": round(delta, 2),
                            "reason": f"{record.sportsbook} spread is {abs(delta):g} points off the consensus home spread.",
                        }
                    )

    if "total" in markets:
        total_records = [record for record in records if record.markets.total]
        if len(total_records) >= 3:
            consensus = median(record.markets.total.line for record in total_records if record.markets.total)
            for record in total_records:
                total = record.markets.total
                assert total is not None
                delta = total.line - consensus
                if abs(delta) >= threshold:
                    outliers.append(
                        {
                            **_record_label(record),
                            "market": "total",
                            "line": total.line,
                            "consensus_line": consensus,
                            "delta_points": round(delta, 2),
                            "reason": f"{record.sportsbook} total is {abs(delta):g} points off the consensus total.",
                        }
                    )
    return outliers


def _outlier_candidates(
    games: dict[str, list[OddsRecord]],
    *,
    markets: set[MarketName],
    price_outlier_probability_delta: float,
    line_outlier_points: float,
) -> list[dict[str, Any]]:
    outliers: list[dict[str, Any]] = []
    for records in games.values():
        if "moneyline" in markets:
            outliers.extend(_moneyline_outliers(records, threshold=price_outlier_probability_delta))
        outliers.extend(_line_outliers(records, threshold=line_outlier_points, markets=markets))
    return sorted(outliers, key=lambda item: abs(item.get("delta_probability_points", item.get("delta_points", 0))), reverse=True)


def _outlier_summary(outliers: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "side_level_flags": sum(1 for item in outliers if item.get("market") == "moneyline"),
        "line_level_flags": sum(1 for item in outliers if item.get("market") in {"spread", "total"}),
        "affected_events": len({item["game_id"] for item in outliers}),
        "affected_books": len({item["sportsbook"] for item in outliers}),
    }


def _arbitrage_candidates(games: dict[str, list[OddsRecord]], markets: set[MarketName]) -> list[dict[str, Any]]:
    if "moneyline" not in markets:
        return []

    candidates: list[dict[str, Any]] = []
    for records in games.values():
        priced = [record for record in records if record.markets.moneyline]
        if len(priced) < 2:
            continue
        first = records[0]
        best_home = max(
            priced,
            key=lambda record: american_to_decimal_odds(record.markets.moneyline.home_odds),  # type: ignore[union-attr]
        )
        best_away = max(
            priced,
            key=lambda record: american_to_decimal_odds(record.markets.moneyline.away_odds),  # type: ignore[union-attr]
        )
        home_odds = best_home.markets.moneyline.home_odds  # type: ignore[union-attr]
        away_odds = best_away.markets.moneyline.away_odds  # type: ignore[union-attr]
        hold = arbitrage_hold(home_odds, away_odds)
        if hold < 1:
            candidates.append(
                {
                    "game_id": first.game_id,
                    "matchup": f"{first.away_team} @ {first.home_team}",
                    "market": "moneyline",
                    "hold_pct": pct(hold),
                    "underround_pct": pct(1 - hold),
                    "stake_roi_pct_before_limits": pct((1 / hold) - 1),
                    "profit_pct_before_limits": pct((1 / hold) - 1),
                    "legs": [
                        {
                            "side": first.home_team,
                            "sportsbook": best_home.sportsbook,
                            "odds": home_odds,
                            "decimal_odds": money(american_to_decimal_odds(home_odds)),
                        },
                        {
                            "side": first.away_team,
                            "sportsbook": best_away.sportsbook,
                            "odds": away_odds,
                            "decimal_odds": money(american_to_decimal_odds(away_odds)),
                        },
                    ],
                    "reason": "Best cross-book moneyline prices imply less than 100% hold before limits and execution risk.",
                }
            )
    return sorted(candidates, key=lambda item: item["profit_pct_before_limits"], reverse=True)


def _missing_data_warnings(
    *,
    records: list[OddsRecord],
    all_game_ids: set[str],
    requested_markets: set[MarketName],
    game_ids: list[str] | None,
    team_query: str | None,
    sportsbooks: list[str] | None,
) -> list[dict[str, Any]]:
    warnings: list[dict[str, Any]] = []
    if game_ids:
        missing_game_ids = sorted(set(game_ids) - all_game_ids)
        for game_id in missing_game_ids:
            warnings.append({"type": "missing_game", "message": f"No records found for game_id '{game_id}'."})

    if team_query and not records:
        warnings.append({"type": "missing_team", "message": f"No games matched team query '{team_query}'."})

    for record in records:
        missing = [
            market
            for market in requested_markets
            if getattr(record.markets, market) is None
        ]
        if missing:
            warnings.append(
                {
                    **_record_label(record),
                    "type": "missing_market",
                    "missing_markets": missing,
                    "message": f"{record.sportsbook} is missing {', '.join(missing)} for {record.game_id}.",
                }
            )

    if sportsbooks and not records:
        warnings.append(
            {
                "type": "missing_sportsbook_scope",
                "message": f"No records matched sportsbook filter: {', '.join(sportsbooks)}.",
            }
        )

    return warnings


def _sportsbook_quality(
    records: list[OddsRecord],
    *,
    stale_candidates: list[dict[str, Any]],
    outlier_candidates: list[dict[str, Any]],
    requested_markets: set[MarketName],
) -> list[dict[str, Any]]:
    margin_by_book: dict[str, list[float]] = defaultdict(list)
    missing_by_book: Counter[str] = Counter()

    for record in records:
        if "moneyline" in requested_markets and record.markets.moneyline:
            ml = record.markets.moneyline
            margin_by_book[record.sportsbook].append(vig_for_two_way(ml.home_odds, ml.away_odds))
        if "spread" in requested_markets and record.markets.spread:
            spread = record.markets.spread
            margin_by_book[record.sportsbook].append(vig_for_two_way(spread.home_odds, spread.away_odds))
        if "total" in requested_markets and record.markets.total:
            total = record.markets.total
            margin_by_book[record.sportsbook].append(vig_for_two_way(total.over_odds, total.under_odds))

        for market in requested_markets:
            if getattr(record.markets, market) is None:
                missing_by_book[record.sportsbook] += 1

    stale_by_book = Counter(item["sportsbook"] for item in stale_candidates)
    outlier_by_book = Counter(item["sportsbook"] for item in outlier_candidates)

    rankings: list[dict[str, Any]] = []
    for sportsbook in sorted({record.sportsbook for record in records}):
        margins = margin_by_book.get(sportsbook, [])
        avg_margin = sum(margins) / len(margins) if margins else 0
        score = pct(avg_margin) + (stale_by_book[sportsbook] * 5) + (outlier_by_book[sportsbook] * 4) + (missing_by_book[sportsbook] * 3)
        if stale_by_book[sportsbook] or outlier_by_book[sportsbook] >= 2:
            tier = "avoid_or_review"
        elif score <= 4:
            tier = "strong"
        elif score <= 8:
            tier = "watch"
        else:
            tier = "review"

        rankings.append(
            {
                "sportsbook": sportsbook,
                "average_margin_pct": pct(avg_margin),
                "stale_count": stale_by_book[sportsbook],
                "outlier_count": outlier_by_book[sportsbook],
                "missing_market_count": missing_by_book[sportsbook],
                "quality_score": round(score, 2),
                "tier": tier,
            }
        )

    return sorted(rankings, key=lambda item: (item["quality_score"], item["average_margin_pct"], item["sportsbook"]))


def build_market_snapshot(
    *,
    game_ids: list[str] | None = None,
    team_query: str | None = None,
    markets: list[MarketName] | None = None,
    sportsbooks: list[str] | None = None,
    stale_minutes: int = 120,
    price_outlier_probability_delta: float = 0.08,
    line_outlier_points: float = 2.0,
    data_path: str | None = None,
) -> dict[str, Any]:
    requested_markets = set(markets or DEFAULT_MARKETS)
    dataset = load_dataset(data_path)
    records = records_for_scope(
        game_ids=game_ids,
        team_query=team_query,
        sportsbooks=sportsbooks,
        data_path=data_path,
    )
    games = _group_by_game(records)
    all_game_ids = {record.game_id for record in records}

    stale = _stale_candidates(games, stale_minutes=stale_minutes)
    outliers = _outlier_candidates(
        games,
        markets=requested_markets,
        price_outlier_probability_delta=price_outlier_probability_delta,
        line_outlier_points=line_outlier_points,
    )
    warnings = _missing_data_warnings(
        records=records,
        all_game_ids=all_game_ids,
        requested_markets=requested_markets,
        game_ids=game_ids,
        team_query=team_query,
        sportsbooks=sportsbooks,
    )
    arbitrage = _arbitrage_candidates(games, requested_markets)
    line_timestamps = [record.last_updated for record in records]

    game_snapshots: list[dict[str, Any]] = []
    for game_records in games.values():
        first = game_records[0]
        game_snapshots.append(
            {
                "game_id": first.game_id,
                "sport": first.sport,
                "home_team": first.home_team,
                "away_team": first.away_team,
                "matchup": f"{first.away_team} @ {first.home_team}",
                "commence_time": _as_iso(first.commence_time),
                "sportsbooks_available": sorted(record.sportsbook for record in game_records),
                "consensus": _consensus_for_game(game_records, requested_markets),
                "best_available": _best_available_for_game(game_records, requested_markets),
                "vig_no_vig_facts": [
                    _vig_facts_for_record(record, requested_markets)
                    for record in sorted(game_records, key=lambda item: item.sportsbook)
                ],
            }
        )

    return {
        "dataset": {
            "description": dataset.description,
            "generated": _as_iso(dataset.generated),
            "notes": dataset.notes,
            "line_timestamp_start": _as_iso(min(line_timestamps)) if line_timestamps else None,
            "line_timestamp_end": _as_iso(max(line_timestamps)) if line_timestamps else None,
        },
        "requested_scope": {
            "game_ids": game_ids,
            "team_query": team_query,
            "markets": sorted(requested_markets),
            "sportsbooks": sportsbooks,
            "stale_minutes": stale_minutes,
            "price_outlier_probability_delta": price_outlier_probability_delta,
            "line_outlier_points": line_outlier_points,
        },
        "summary": {
            "games_in_scope": len(games),
            "odds_records_in_scope": len(records),
            "sports_in_scope": sorted({record.sport for record in records}),
            "sportsbooks_in_scope": sorted({record.sportsbook for record in records}),
            "stale_candidate_count": len(stale),
            "outlier_candidate_count": len(outliers),
            "outlier_summary": _outlier_summary(outliers),
            "arbitrage_candidate_count": len(arbitrage),
            "warning_count": len(warnings),
        },
        "games": game_snapshots,
        "stale_line_candidates": stale,
        "outlier_candidates": outliers,
        "outlier_summary": _outlier_summary(outliers),
        "arbitrage_candidates": arbitrage,
        "sportsbook_quality_rankings": _sportsbook_quality(
            records,
            stale_candidates=stale,
            outlier_candidates=outliers,
            requested_markets=requested_markets,
        ),
        "missing_data_warnings": warnings,
    }
