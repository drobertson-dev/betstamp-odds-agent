# Betstamp Odds Agent Evals

This directory is a lightweight private eval pack for the take-home. It is not
fed into the agent prompt. The cases are meant to verify that the agent remains
tool-grounded, math-correct, scoped, conversational, and honest about missing
data.

I intentionally did not add a full LLM-as-judge harness for v1. That would add
cost and flakiness right before a demo. Instead, the repo keeps:

- `core-market-qa.jsonl`: curated prompts, expected facts, and red flags
- `scorecard.md`: manual scoring rubric for a briefing/follow-up run
- runtime tests that validate the eval file shape and keep IDs unique

This gives reviewers a clear QA story while leaving room to add automated runs
later.

## Running The Eval Manually

1. Start the stack.
2. Open the chat UI.
3. Run a small subset first: `daily-briefing`, `den-mil-scope`,
   `math-arb`, `counterfactual-cleaning`, and `missing-injury-data`.
4. Compare the answer against `expected_facts` and `must_not_say`.
5. Record notes in a local scratch file or PR comment.

The expected facts should be treated as semantic checks, not exact prose.
