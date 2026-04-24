from __future__ import annotations

from typing import Annotated, Any, Literal

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from betstamp_agent.domain.math import implied_probability_to_american
from betstamp_agent.domain.models import MarketName
from betstamp_agent.domain.snapshot import build_market_snapshot


class MarketSnapshotInput(BaseModel):
    game_ids: list[str] | None = Field(
        default=None,
        description="Optional exact event/game id filters. Omit to analyze every event in the current odds snapshot.",
    )
    team_query: str | None = Field(
        default=None,
        description="Optional case-insensitive team or city search from the loaded odds source.",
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
        description="Flag rows this many minutes behind the freshest line in the same event.",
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
    detail_level: Literal["brief", "briefing", "standard"] = Field(
        default="briefing",
        description="Controls compact analyst facts. Use briefing for daily briefs and brief for quick follow-ups.",
    )
    max_items: int = Field(
        default=10,
        ge=1,
        le=10,
        description="Maximum items per section in the compact text response.",
    )


def _fmt_odds(value: Any) -> str:
    if isinstance(value, int | float):
        return f"+{value:g}" if value > 0 else f"{value:g}"
    return str(value)


def _line(item: dict[str, Any]) -> str:
    if "line" in item:
        if item.get("market") == "total" and isinstance(item["line"], int | float):
            return f" {item['line']:g}"
        return f" {item['line']:+g}" if isinstance(item["line"], int | float) else f" {item['line']}"
    return ""


def _fair_odds(probability_pct: float) -> int:
    return implied_probability_to_american(probability_pct / 100)


def _quality_status(tier: str) -> str:
    return {
        "strong": "clean",
        "watch": "clean",
        "review": "review",
        "avoid_or_review": "review before use",
    }.get(tier, tier.replace("_", " "))


def _format_consensus(game: dict[str, Any]) -> str:
    consensus = game.get("consensus", {})
    parts = [f"{game['game_id']}: {game['matchup']}"]
    moneyline = consensus.get("moneyline")
    if isinstance(moneyline, dict):
        parts.append(
            f"ML {moneyline['home_team']} {moneyline['home_no_vig_probability_pct']}% fair "
            f"{_fmt_odds(moneyline['home_fair_american_odds'])}; "
            f"{moneyline['away_team']} {moneyline['away_no_vig_probability_pct']}% fair "
            f"{_fmt_odds(moneyline['away_fair_american_odds'])}; fav {moneyline['favorite']}"
        )
    spread = consensus.get("spread")
    if isinstance(spread, dict):
        parts.append(f"spread {spread['favorite']} / home {spread['consensus_home_line']:+g}")
    total = consensus.get("total")
    if isinstance(total, dict):
        parts.append(f"total {total['consensus_total']:g}")
    return " | ".join(parts)


def _format_snapshot_text(snapshot: dict[str, Any], *, detail_level: str, max_items: int) -> str:
    dataset = snapshot["dataset"]
    summary = snapshot["summary"]
    outlier_summary = snapshot["outlier_summary"]
    scope = snapshot["requested_scope"]
    section_limit = min(max_items, 3 if detail_level == "brief" else max_items)
    consensus_limit = section_limit if detail_level == "brief" else summary["games_in_scope"]

    lines: list[str] = [
        "BETSTAMP MARKET SNAPSHOT",
        f"Snapshot generated: {dataset['generated']}.",
        (
            f"Line timestamps in scope: {dataset['line_timestamp_start']} to {dataset['line_timestamp_end']}."
            if dataset.get("line_timestamp_start") and dataset.get("line_timestamp_end")
            else "Line timestamps in scope: none."
        ),
        (
            f"Coverage: sports={', '.join(summary['sports_in_scope']) or 'unknown'}, "
            f"events={summary['games_in_scope']}, records={summary['odds_records_in_scope']}, "
            f"markets={', '.join(scope['markets'])}, sportsbooks={len(summary['sportsbooks_in_scope'])}."
        ),
        (
            f"Flags: {summary['stale_candidate_count']} stale, "
            f"{summary['outlier_candidate_count']} outlier flags "
            f"({outlier_summary['side_level_flags']} side-level, {outlier_summary['line_level_flags']} line-level; "
            f"{outlier_summary['affected_events']} affected events, {outlier_summary['affected_books']} affected books), "
            f"{summary['arbitrage_candidate_count']} arbitrage candidates, "
            f"{summary['warning_count']} warnings."
        ),
        "",
        "Consensus overview:",
    ]

    for game in snapshot["games"][:consensus_limit]:
        lines.append(f"- {_format_consensus(game)}")

    stale = snapshot["stale_line_candidates"][:section_limit]
    lines.extend(["", "Stale-line candidates:"])
    if stale:
        for item in stale:
            lines.append(
                f"- {item['game_id']} {item['sportsbook']}: {item['lag_minutes']:g} min stale "
                f"(updated {item['last_updated']}, freshest {item['latest_in_game']})."
            )
    else:
        lines.append("- None above threshold.")

    outliers = snapshot["outlier_candidates"][:section_limit]
    lines.extend(["", "Outlier candidates:"])
    if outliers:
        for item in outliers:
            if item["market"] == "moneyline":
                lines.append(
                    f"- {item['game_id']} {item['sportsbook']} ML {item['team']} {_fmt_odds(item['odds'])}: "
                    f"book no-vig {item['book_no_vig_probability_pct']}% vs consensus "
                    f"{item['consensus_no_vig_probability_pct']}% "
                    f"(fair {_fmt_odds(_fair_odds(item['consensus_no_vig_probability_pct']))}); "
                    f"{item['delta_probability_points']:+g} probability points."
                )
            else:
                lines.append(
                    f"- {item['game_id']} {item['sportsbook']} {item['market']} {item.get('line')}: "
                    f"consensus {item['consensus_line']}; {item['delta_points']:+g} points."
                )
    else:
        lines.append("- None above threshold.")

    arbitrage = snapshot["arbitrage_candidates"][:section_limit]
    lines.extend(["", "Arbitrage candidates:"])
    if arbitrage:
        for item in arbitrage:
            legs = "; ".join(
                f"{leg['side']} at {leg['sportsbook']} {_fmt_odds(leg['odds'])}" for leg in item["legs"]
            )
            lines.append(
                f"- {item['game_id']} {item['market']}: hold {item['hold_pct']}%, "
                f"underround {item['underround_pct']}%, stake ROI {item['stake_roi_pct_before_limits']}% "
                f"before limits. Legs: {legs}."
            )
    else:
        lines.append("- None detected.")

    lines.extend(["", "Best moneyline prices by event:"])
    best_rows: list[str] = []
    for game in snapshot["games"]:
        moneyline = [item for item in game["best_available"] if item["market"] == "moneyline"]
        if moneyline:
            legs = "; ".join(f"{item['side']} {item['sportsbook']} {_fmt_odds(item['odds'])}" for item in moneyline)
            best_rows.append(f"- {game['game_id']}: {legs}.")
        if len(best_rows) >= section_limit:
            break
    lines.extend(best_rows or ["- None available in scope."])

    lines.extend(["", "Best spread/total line highlights:"])
    line_rows: list[str] = []
    for game in snapshot["games"]:
        for item in game["best_available"]:
            if item["market"] == "moneyline":
                continue
            line_rows.append(
                f"- {game['game_id']} {item['market']} {item['side']}{_line(item)} "
                f"at {item['sportsbook']} {_fmt_odds(item['odds'])}"
            )
            if len(line_rows) >= section_limit:
                break
        if len(line_rows) >= section_limit:
            break
    lines.extend(line_rows or ["- None available in scope."])

    lines.extend(["", "Sportsbook quality ranking:"])
    for rank, item in enumerate(snapshot["sportsbook_quality_rankings"][:section_limit], start=1):
        lines.append(
            f"- {rank}. {item['sportsbook']} - {_quality_status(item['tier'])}: score {item['quality_score']}, "
            f"avg margin {item['average_margin_pct']}%, stale {item['stale_count']}, outliers {item['outlier_count']}."
        )

    warnings = snapshot["missing_data_warnings"][:section_limit]
    lines.extend(["", "Warnings:"])
    if warnings:
        for item in warnings:
            lines.append(f"- {item['message']}")
    else:
        lines.append("- No missing-data warnings in scope.")

    lines.extend(
        [
            "",
            "Math and confidence notes:",
            f"- Stale threshold: {scope['stale_minutes']} minutes behind the freshest record in the same event.",
            f"- Moneyline outlier threshold: {scope['price_outlier_probability_delta'] * 100:g} no-vig probability points.",
            f"- Spread/total outlier threshold: {scope['line_outlier_points']:g} points from consensus.",
            "- Consensus lines/probabilities are medians from books in scope; no external weighting is applied.",
            "- Fair odds are no-vig American odds derived from normalized two-way probabilities.",
            "- Arbitrage stake ROI is calculated as 1 / hold - 1; underround is 100% - hold.",
            "- Arbitrage is theoretical before limits, bet rejection, stale data, and line movement.",
            "- Preserve raw odds, raw implied probability, book no-vig probability, consensus no-vig probability, fair odds, hold, underround, and stake ROI as separate concepts.",
            "- For briefings, synthesize the important signals rather than restating every consensus row.",
        ]
    )

    lines.extend(
        [
            "",
            "Tool note: raw records and full per-book vig tables are intentionally omitted to keep context small. "
            "Call again with game_ids, team_query, markets, or sportsbooks for a narrower drilldown.",
        ]
    )
    return "\n".join(lines)


@tool(args_schema=MarketSnapshotInput)
def get_market_snapshot(
    game_ids: list[str] | None = None,
    team_query: str | None = None,
    markets: list[MarketName] | None = None,
    sportsbooks: list[str] | None = None,
    stale_minutes: Annotated[int, "Minutes behind market freshness threshold"] = 120,
    price_outlier_probability_delta: Annotated[float, "No-vig probability outlier threshold"] = 0.08,
    line_outlier_points: Annotated[float, "Spread/total line outlier threshold"] = 2.0,
    detail_level: Annotated[Literal["brief", "briefing", "standard"], "Compact response detail level"] = "briefing",
    max_items: Annotated[int, "Maximum items per section"] = 10,
) -> str:
    """Return a compact deterministic odds-market snapshot for Betstamp analysis.

    Use this before generating briefings or answering detailed market follow-ups. The tool
    performs the odds math; the agent should interpret, rank, and explain the results.
    Use filters for narrow follow-ups instead of inspecting the raw source records.
    """

    snapshot = build_market_snapshot(
        game_ids=game_ids,
        team_query=team_query,
        markets=markets,
        sportsbooks=sportsbooks,
        stale_minutes=stale_minutes,
        price_outlier_probability_delta=price_outlier_probability_delta,
        line_outlier_points=line_outlier_points,
    )
    return _format_snapshot_text(snapshot, detail_level=detail_level, max_items=max_items)
