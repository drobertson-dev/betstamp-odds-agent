from __future__ import annotations

from betstamp_agent.domain.snapshot import build_market_snapshot
from betstamp_agent.tools import get_market_snapshot


def test_snapshot_includes_expected_scope() -> None:
    snapshot = build_market_snapshot()

    assert snapshot["summary"]["games_in_scope"] == 10
    assert snapshot["summary"]["odds_records_in_scope"] == 80
    assert snapshot["summary"]["sports_in_scope"] == ["NBA"]
    assert snapshot["summary"]["outlier_summary"] == {
        "side_level_flags": 2,
        "line_level_flags": 2,
        "affected_events": 3,
        "affected_books": 3,
    }
    assert "Pinnacle" in snapshot["summary"]["sportsbooks_in_scope"]


def test_snapshot_finds_seeded_stale_lines() -> None:
    snapshot = build_market_snapshot()
    stale = {(item["game_id"], item["sportsbook"]) for item in snapshot["stale_line_candidates"]}

    assert ("nba_20260320_lal_bos", "PointsBet") in stale
    assert ("nba_20260320_dal_phx", "BetRivers") in stale
    assert ("nba_20260320_atl_cha", "Caesars") in stale


def test_snapshot_finds_seeded_outliers() -> None:
    snapshot = build_market_snapshot()
    outliers = snapshot["outlier_candidates"]

    assert any(
        item["game_id"] == "nba_20260320_den_mil"
        and item["sportsbook"] == "BetMGM"
        and item["market"] == "moneyline"
        for item in outliers
    )
    assert any(
        item["game_id"] == "nba_20260320_por_uta"
        and item["sportsbook"] == "Caesars"
        and item["market"] == "total"
        for item in outliers
    )


def test_snapshot_finds_moneyline_arbitrage() -> None:
    snapshot = build_market_snapshot()
    arbitrage = snapshot["arbitrage_candidates"]

    den_mil = next(item for item in arbitrage if item["game_id"] == "nba_20260320_den_mil")
    assert den_mil["profit_pct_before_limits"] > 7
    assert den_mil["underround_pct"] == 7.51
    assert den_mil["stake_roi_pct_before_limits"] == 8.12
    assert {leg["sportsbook"] for leg in den_mil["legs"]} == {"PointsBet", "BetMGM"}


def test_snapshot_can_scope_to_team_query() -> None:
    snapshot = build_market_snapshot(team_query="Knicks", markets=["moneyline"])

    assert snapshot["summary"]["games_in_scope"] == 1
    assert snapshot["games"][0]["game_id"] == "nba_20260320_gsw_nyk"
    assert snapshot["requested_scope"]["markets"] == ["moneyline"]


def test_snapshot_ranks_sportsbook_quality() -> None:
    snapshot = build_market_snapshot()
    rankings = snapshot["sportsbook_quality_rankings"]

    assert rankings[0]["sportsbook"] == "Pinnacle"
    assert any(item["sportsbook"] == "Caesars" and item["stale_count"] >= 1 for item in rankings)


def test_tool_returns_compact_text_instead_of_full_snapshot_json() -> None:
    result = get_market_snapshot.invoke({})

    assert isinstance(result, str)
    assert len(result) < 8000
    assert "BETSTAMP MARKET SNAPSHOT" in result
    assert "Snapshot generated: 2026-03-17T18:42:00Z" in result
    assert "Line timestamps in scope: 2026-03-19T08:00:00Z to 2026-03-19T18:41:00Z" in result
    assert "Coverage: sports=NBA, events=10" in result
    assert "4 outlier flags (2 side-level, 2 line-level; 3 affected events, 3 affected books)" in result
    assert "stake ROI" in result
    assert "underround" in result
    assert "medians from books in scope" in result
    assert "synthesize the important signals" in result
    assert "review before use" in result
    assert "Dataset:" not in result
    assert "sample data" not in result
    assert "Stale-line candidates" in result
    assert "Arbitrage candidates" in result
    assert "Math and confidence notes" in result
    assert "raw records" in result
    assert '"vig_no_vig_facts"' not in result


def test_tool_distinguishes_generated_timestamp_from_event_line_timestamps() -> None:
    snapshot = build_market_snapshot(team_query="Milwaukee")

    assert snapshot["dataset"]["generated"] == "2026-03-17T18:42:00Z"
    assert snapshot["dataset"]["line_timestamp_start"] == "2026-03-19T18:04:00Z"
    assert snapshot["dataset"]["line_timestamp_end"] == "2026-03-19T18:41:00Z"
    assert snapshot["outlier_summary"] == {
        "side_level_flags": 2,
        "line_level_flags": 0,
        "affected_events": 1,
        "affected_books": 1,
    }

    result = get_market_snapshot.invoke({"team_query": "Milwaukee", "detail_level": "brief"})

    assert "Snapshot generated: 2026-03-17T18:42:00Z" in result
    assert "Line timestamps in scope: 2026-03-19T18:04:00Z to 2026-03-19T18:41:00Z" in result
    assert "2 outlier flags (2 side-level, 0 line-level; 1 affected events, 1 affected books)" in result


def test_default_tool_briefing_scope_includes_every_game_consensus() -> None:
    result = get_market_snapshot.invoke({})

    for game_id in [
        "nba_20260320_atl_cha",
        "nba_20260320_chi_tor",
        "nba_20260320_cle_okc",
        "nba_20260320_dal_phx",
        "nba_20260320_den_mil",
        "nba_20260320_gsw_nyk",
        "nba_20260320_lal_bos",
        "nba_20260320_mia_phi",
        "nba_20260320_min_sac",
        "nba_20260320_por_uta",
    ]:
        assert game_id in result

    assert "Boston Celtics 66.05% fair -195" in result
    assert "updated 2026-03-19T09:15:00Z" in result


def test_tool_supports_narrow_brief_scope() -> None:
    result = get_market_snapshot.invoke(
        {
            "team_query": "Knicks",
            "markets": ["moneyline"],
            "detail_level": "brief",
            "max_items": 2,
        }
    )

    assert "events=1" in result
    assert "nba_20260320_gsw_nyk" in result
    assert "markets=moneyline" in result
    assert len(result) < 3000
