from __future__ import annotations

from betstamp_agent.domain.snapshot import build_market_snapshot


def test_snapshot_includes_expected_scope() -> None:
    snapshot = build_market_snapshot()

    assert snapshot["summary"]["games_in_scope"] == 10
    assert snapshot["summary"]["odds_records_in_scope"] == 80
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
