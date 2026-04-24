<script setup lang="ts">
import { isComplexValue } from './utils'

type ToolCallLike = {
  name?: string
  id?: string
  args?: unknown
  type?: string
}

defineProps<{
  toolCalls: ToolCallLike[]
}>()

function getLabel(toolCall: ToolCallLike): string {
  if (toolCall.type === 'server_tool_call') return 'Server Tool Call'
  return 'Tool Call'
}

function getArgsCount(toolCall: ToolCallLike): number {
  if (!toolCall.args) return 0
  if (typeof toolCall.args !== 'object') return 1
  if (Array.isArray(toolCall.args)) return toolCall.args.length
  return Object.keys(toolCall.args as Record<string, unknown>).length
}

function getArgsSummary(toolCall: ToolCallLike): string {
  const count = getArgsCount(toolCall)
  if (count === 0) return 'no args'
  if (count === 1) return '1 arg'
  return `${count} args`
}

function formatArgs(toolCall: ToolCallLike): string {
  if (!toolCall.args) return '{}'

  if (typeof toolCall.args === 'string') return toolCall.args

  if (isComplexValue(toolCall.args)) {
    try {
      return JSON.stringify(toolCall.args, null, 2)
    } catch {
      // fallthrough
    }
  }

  return String(toolCall.args)
}
</script>

<template>
  <div
    v-if="toolCalls && toolCalls.length > 0"
    class="flex flex-col gap-2"
  >
    <details
      v-for="(tc, idx) in toolCalls"
      :key="idx"
      class="rounded-md border bg-muted/40"
    >
      <summary class="flex cursor-pointer items-center justify-between gap-2 px-3 py-2">
        <div class="flex items-center gap-2">
          <span class="text-xs font-semibold tracking-wide text-muted-foreground">
            {{ getLabel(tc) }}
          </span>
          <code class="rounded bg-muted/60 px-1 py-0.5 text-xs">
            {{ tc.name || 'tool' }}
          </code>
          <span class="text-xs text-muted-foreground">{{ getArgsSummary(tc) }}</span>
        </div>
        <code
          v-if="tc.id"
          class="text-xs text-muted-foreground"
        >
          {{ tc.id }}
        </code>
      </summary>
      <div class="px-3 pb-3">
        <pre
          class="max-h-80 overflow-auto rounded bg-muted/30 p-2 font-mono text-xs whitespace-pre-wrap"
          >{{ formatArgs(tc) }}</pre
        >
      </div>
    </details>
  </div>
</template>
