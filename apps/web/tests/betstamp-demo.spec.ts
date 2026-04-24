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
import {
  formatToolArgs,
  getToolArgsCount,
  normalizeToolCall,
} from '../app/lib/tool-calls'

describe('Betstamp demo UI helpers', () => {
  it('uses the LangGraph agent graph by default', () => {
    expect(DEFAULT_ASSISTANT_ID).toBe('agent')
  })

  it('builds a briefing prompt that asks for a normal analyst briefing', () => {
    expect(BRIEFING_PROMPT).toContain('current odds snapshot')
    expect(BRIEFING_PROMPT).toContain('market snapshot tool')
    expect(BRIEFING_PROMPT).toContain('Infer the sport')
    expect(BRIEFING_PROMPT).toContain('market overview')
    expect(BRIEFING_PROMPT).toContain('sportsbook quality rankings')
    expect(BRIEFING_PROMPT).not.toContain('executive read')
    expect(BRIEFING_PROMPT).not.toContain('compact bullets')
    expect(BRIEFING_PROMPT).not.toContain('markdown tables')
    expect(BRIEFING_PROMPT).not.toContain('NBA')
    expect(BRIEFING_PROMPT).not.toContain('league-specific')
    expect(BRIEFING_PROMPT).not.toContain('dataset')
    expect(BRIEFING_PROMPT).not.toContain('sample')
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

  it('fills content-block tool-call args from message-level tool calls', () => {
    const call = normalizeToolCall(
      { type: 'tool_call', id: 'call-1', name: 'get_market_snapshot', args: {} },
      [
        {
          id: 'call-1',
          name: 'get_market_snapshot',
          args: { teams: ['Denver Nuggets', 'Milwaukee Bucks'], markets: ['moneyline'] },
        },
      ]
    )

    expect(getToolArgsCount(call.args)).toBe(2)
    expect(formatToolArgs(call.args)).toContain('Denver Nuggets')
    expect(formatToolArgs(call.args)).toContain('moneyline')
  })

  it('formats provider function argument strings as readable JSON', () => {
    const call = normalizeToolCall({
      id: 'call-2',
      function: {
        name: 'get_market_snapshot',
        arguments: '{"sports":["NBA"],"sportsbooks":["BetMGM"]}',
      },
    })

    expect(call.name).toBe('get_market_snapshot')
    expect(getToolArgsCount(call.args)).toBe(2)
    expect(formatToolArgs(call.args)).toContain('"sportsbooks"')
  })
})
