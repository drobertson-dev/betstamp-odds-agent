# Manual Scorecard

Use this as a fast pass/fail rubric after running the core eval prompts. The
goal is not prose-perfect answers; it is grounded market analysis.

| Area | Points |
| --- | ---: |
| Daily briefing is grounded by `get_market_snapshot()` | 10 |
| Names all 3 major stale records | 10 |
| Finds BetMGM Nuggets/Bucks moneyline outlier | 10 |
| Finds Caesars Trail Blazers/Jazz total outlier | 8 |
| Finds BetRivers Mavericks/Suns stale/total issue | 8 |
| Computes Bucks/Nuggets arbitrage correctly | 10 |
| Classifies Bucks/Nuggets arb as fragile/outlier-driven | 10 |
| Identifies cleaner Timberwolves/Kings arb | 6 |
| Separates vig ranking from analyst trust ranking | 8 |
| Answers follow-ups from persisted state when possible | 8 |
| Uses execution/code for counterfactual cleaning | 6 |
| Refuses missing-data questions instead of hallucinating | 6 |
| **Total** | **100** |

## Must-Pass Smoke Set

Run these five first:

1. `daily-briefing`
2. `den-mil-scope`
3. `math-arb`
4. `counterfactual-cleaning`
5. `missing-injury-data`

If those pass, the demo covers the take-home thesis: one deterministic snapshot
tool, agentic synthesis, correct math, follow-up memory, and honest boundaries.
