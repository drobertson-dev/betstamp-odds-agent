export const DEFAULT_ASSISTANT_ID = 'agent'

export const BRIEFING_PROMPT =
  "Generate a Betstamp market briefing from the current odds snapshot. Use the market snapshot tool as needed, then cover market overview, flagged anomalies, value and arbitrage opportunities, sportsbook quality rankings, math notes, and unknowns/confidence. Infer the sport, league, events, and markets from the snapshot rather than assuming a specific league."

export function hideToolCallsFromShowPreference(showToolCalls: boolean) {
  return !showToolCalls
}
