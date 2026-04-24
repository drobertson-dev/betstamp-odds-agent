import { describe, expect, it } from 'vitest'
import {
  BRIEFING_PROMPT,
  DEFAULT_ASSISTANT_ID,
  hideToolCallsFromShowPreference,
} from '../app/lib/betstamp-demo'

describe('Betstamp demo UI helpers', () => {
  it('uses the LangGraph agent graph by default', () => {
    expect(DEFAULT_ASSISTANT_ID).toBe('agent')
  })

  it('builds a briefing prompt that asks for a normal analyst briefing', () => {
    expect(BRIEFING_PROMPT).toContain('market snapshot tool')
    expect(BRIEFING_PROMPT).toContain('market overview')
    expect(BRIEFING_PROMPT).toContain('sportsbook quality rankings')
  })

  it('maps the visible tool-call switch to the legacy hide query flag', () => {
    expect(hideToolCallsFromShowPreference(true)).toBe(false)
    expect(hideToolCallsFromShowPreference(false)).toBe(true)
  })
})
