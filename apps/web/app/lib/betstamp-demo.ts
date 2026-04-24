export const DEFAULT_ASSISTANT_ID = 'agent'

export const BRIEFING_PROMPT =
  "Generate today's Betstamp market briefing from the sample NBA odds dataset. Call get_market_snapshot first, then include market overview, flagged anomalies, value and arbitrage opportunities, sportsbook quality rankings, math notes, and unknowns/confidence."

export function hideToolCallsFromShowPreference(showToolCalls: boolean) {
  return !showToolCalls
}
