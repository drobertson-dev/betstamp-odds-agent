import { describe, expect, it } from 'vitest'
import {
  BRIEFING_PROMPT,
  DEFAULT_ASSISTANT_ID,
  hideToolCallsFromShowPreference,
} from '../app/lib/betstamp-demo'
import {
  getVisibleContentBlocks,
  isToolContentBlock,
  shouldRenderMessage,
} from '../app/lib/tool-visibility'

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

  it('hides tool messages and tool-only assistant messages', () => {
    expect(shouldRenderMessage({ type: 'tool', content: 'result' }, true)).toBe(false)
    expect(
      shouldRenderMessage(
        {
          type: 'ai',
          content: [{ type: 'tool_call', name: 'get_market_snapshot' }],
          tool_calls: [{ name: 'get_market_snapshot' }],
        },
        true
      )
    ).toBe(false)
    expect(
      shouldRenderMessage(
        {
          type: 'ai',
          content: 'Here is the briefing.',
          tool_calls: [{ name: 'get_market_snapshot' }],
        },
        true
      )
    ).toBe(true)
  })

  it('filters all tool content block variants when traces are hidden', () => {
    expect(isToolContentBlock({ type: 'server_tool_call_result' })).toBe(true)
    expect(isToolContentBlock({ type: 'tool_result' })).toBe(true)

    const visible = getVisibleContentBlocks(
      [
        { type: 'text', text: 'visible' },
        { type: 'tool_call', name: 'get_market_snapshot' },
        { type: 'server_tool_call_result', content: 'hidden' },
      ],
      true
    )

    expect(visible).toEqual([{ type: 'text', text: 'visible' }])
  })
})
