export const DEFAULT_ASSISTANT_ID = 'agent'

export const BRIEFING_PROMPT =
  "Generate today's Betstamp market briefing from the sample NBA odds dataset. Use the market snapshot tool as needed, then cover market overview, flagged anomalies, value and arbitrage opportunities, sportsbook quality rankings, math notes, and unknowns/confidence."

export function hideToolCallsFromShowPreference(showToolCalls: boolean) {
  return !showToolCalls
}
