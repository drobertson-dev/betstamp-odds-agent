from __future__ import annotations

import math


def american_to_implied_probability(odds: int) -> float:
    """Convert American odds to implied probability."""

    if odds == 0:
        raise ValueError("American odds cannot be zero.")
    if odds < 0:
        return abs(odds) / (abs(odds) + 100)
    return 100 / (odds + 100)


def american_to_decimal_odds(odds: int) -> float:
    """Convert American odds to decimal odds."""

    if odds == 0:
        raise ValueError("American odds cannot be zero.")
    if odds < 0:
        return 1 + (100 / abs(odds))
    return 1 + (odds / 100)


def implied_probability_to_american(probability: float) -> int:
    """Convert a probability in (0, 1) to rounded fair American odds."""

    if not 0 < probability < 1:
        raise ValueError("Probability must be between 0 and 1.")
    if math.isclose(probability, 0.5):
        return 100
    if probability > 0.5:
        return -round((probability / (1 - probability)) * 100)
    return round(((1 - probability) / probability) * 100)


def vig_for_two_way(odds_a: int, odds_b: int) -> float:
    """Return bookmaker margin for a two-way market."""

    return american_to_implied_probability(odds_a) + american_to_implied_probability(odds_b) - 1


def no_vig_probabilities(odds_a: int, odds_b: int) -> tuple[float, float]:
    """Normalize two implied probabilities so they sum to 1."""

    prob_a = american_to_implied_probability(odds_a)
    prob_b = american_to_implied_probability(odds_b)
    total = prob_a + prob_b
    if total <= 0:
        raise ValueError("Cannot normalize non-positive implied probabilities.")
    return prob_a / total, prob_b / total


def arbitrage_hold(odds_a: int, odds_b: int) -> float:
    """Return the combined reciprocal decimal-odds hold for two opposite sides."""

    return (1 / american_to_decimal_odds(odds_a)) + (1 / american_to_decimal_odds(odds_b))
