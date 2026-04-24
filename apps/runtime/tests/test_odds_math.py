from __future__ import annotations

import math

import pytest

from betstamp_agent.domain.math import (
    american_to_decimal_odds,
    american_to_implied_probability,
    arbitrage_hold,
    implied_probability_to_american,
    no_vig_probabilities,
    vig_for_two_way,
)


def test_american_to_implied_probability() -> None:
    assert american_to_implied_probability(-150) == pytest.approx(0.6)
    assert american_to_implied_probability(200) == pytest.approx(1 / 3)


def test_american_to_decimal_odds() -> None:
    assert american_to_decimal_odds(-200) == pytest.approx(1.5)
    assert american_to_decimal_odds(150) == pytest.approx(2.5)


def test_vig_for_two_way_market() -> None:
    assert vig_for_two_way(-110, -110) == pytest.approx(0.047619, rel=1e-5)


def test_no_vig_probabilities_sum_to_one() -> None:
    home, away = no_vig_probabilities(-150, 130)
    assert home + away == pytest.approx(1)
    assert home > away


def test_implied_probability_to_fair_american_odds() -> None:
    assert implied_probability_to_american(0.6) == -150
    assert implied_probability_to_american(1 / 3) == 200
    assert implied_probability_to_american(0.5) == 100


def test_arbitrage_hold_detects_profitable_cross_book_pair() -> None:
    hold = arbitrage_hold(-121, 165)
    assert hold < 1
    assert math.isclose((1 - hold) * 100, 7.513, rel_tol=1e-3)
