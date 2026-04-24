from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
EVAL_FILE = REPO_ROOT / "evals" / "core-market-qa.jsonl"


def _read_eval_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for line_number, line in enumerate(EVAL_FILE.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as exc:
            raise AssertionError(f"{EVAL_FILE}:{line_number} is not valid JSON") from exc
        cases.append(case)
    return cases


def test_eval_pack_is_curated_and_well_formed() -> None:
    cases = _read_eval_cases()
    ids = [case["id"] for case in cases]

    assert 8 <= len(cases) <= 14
    assert {case["priority"] for case in cases} <= {"must", "should"}
    assert all(ids)
    assert len(ids) == len(set(ids))

    required_fields = {
        "id",
        "category",
        "priority",
        "prompt",
        "expected_tool_behavior",
        "expected_facts",
        "must_not_say",
    }
    for case in cases:
        assert required_fields <= set(case)
        assert isinstance(case["prompt"], str) and len(case["prompt"]) > 20
        assert isinstance(case["expected_tool_behavior"], list)
        assert isinstance(case["expected_facts"], list) and len(case["expected_facts"]) >= 2
        assert isinstance(case["must_not_say"], list)


def test_eval_pack_covers_takehome_behavior_surface() -> None:
    categories = {case["category"] for case in _read_eval_cases()}

    assert {
        "briefing",
        "scoped_lookup",
        "math",
        "sportsbook_quality",
        "memory",
        "execution_escape_hatch",
        "missing_data",
        "tool_discipline",
    } <= categories
