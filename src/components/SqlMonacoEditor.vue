<script setup lang="ts">
import * as monaco from 'monaco-editor'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useThemeStore } from '@/stores/theme'
import { buildSuggestions, type SqlSchemaTable, type SqlSuggestion } from '@/utils/sqlCompletion'

const model = defineModel<string>({ required: true })
const emit = defineEmits<{ ready: [] }>()
const props = withDefaults(
  defineProps<{
    height?: string
    schema?: SqlSchemaTable[]
  }>(),
  {
    height: '420px',
    schema: () => []
  }
)
const host = ref<HTMLElement | null>(null)
const theme = useThemeStore()
let editor: monaco.editor.IStandaloneCodeEditor | null = null
let resizeObserver: ResizeObserver | null = null
let layoutFrame = 0
let completionProvider: monaco.IDisposable | null = null

const KIND_MAP: Record<SqlSuggestion['kind'], monaco.languages.CompletionItemKind> = {
  table: monaco.languages.CompletionItemKind.Struct,
  column: monaco.languages.CompletionItemKind.Field,
  keyword: monaco.languages.CompletionItemKind.Keyword,
  function: monaco.languages.CompletionItemKind.Function
}

function registerCompletion() {
  completionProvider?.dispose()
  completionProvider = monaco.languages.registerCompletionItemProvider('sql', {
    triggerCharacters: ['.', ' '],
    provideCompletionItems(textModel, position) {
      const word = textModel.getWordUntilPosition(position)
      const range: monaco.IRange = {
        startLineNumber: position.lineNumber,
        endLineNumber: position.lineNumber,
        startColumn: word.startColumn,
        endColumn: word.endColumn
      }
      const linePrefix = textModel.getLineContent(position.lineNumber).slice(0, position.column - 1)
      const suggestions = buildSuggestions(props.schema ?? [], textModel.getValue(), linePrefix)
        .map((item) => ({
          label: item.label,
          kind: KIND_MAP[item.kind],
          detail: item.detail,
          insertText: item.insertText,
          filterText: item.filterText,
          sortText: item.sortText,
          range
        }))
      return { suggestions }
    }
  })
}

const scheduleLayout = () => {
  if (layoutFrame || !editor) return
  layoutFrame = window.requestAnimationFrame(() => {
    layoutFrame = 0
    editor?.layout()
  })
}

const layout = () => {
  editor?.layout()
}

defineExpose({ layout })

onMounted(() => {
  if (!host.value) return
  editor = monaco.editor.create(host.value, {
    value: model.value,
    language: 'sql',
    theme: theme.isDark ? 'vs-dark' : 'vs',
    automaticLayout: true,
    minimap: { enabled: false },
    fontSize: 14,
    lineHeight: 24,
    fontFamily: 'JetBrains Mono, Consolas, "Courier New", monospace',
    scrollBeyondLastLine: false,
    padding: { top: 14, bottom: 14 },
    suggestOnTriggerCharacters: true,
    quickSuggestions: { other: true, comments: false, strings: false }
  })
  // Monaco's automaticLayout uses its own observer, but an explicit observer
  // keeps the canvas in sync with the splitter while its CSS grid tracks are
  // changing continuously.  Without this, the DOM box can resize while the
  // editor surface still paints at its previous dimensions.
  if (typeof ResizeObserver !== 'undefined') {
    resizeObserver = new ResizeObserver(() => {
      // ResizeObserver fires after the grid has committed its new box.  Do a
      // synchronous layout here so the editor surface is corrected before
      // the next paint; the rAF fallback also coalesces any follow-up size
      // notifications caused by Monaco itself.
      editor?.layout()
      scheduleLayout()
    })
    resizeObserver.observe(host.value)
  }
  editor.onDidChangeModelContent(() => {
    model.value = editor?.getValue() ?? ''
  })
  registerCompletion()
  emit('ready')
})

watch(model, (value) => {
  if (editor && value !== editor.getValue()) editor.setValue(value)
})

watch(() => theme.mode, (mode) => {
  if (editor) monaco.editor.setTheme(mode === 'dark' ? 'vs-dark' : 'vs')
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  resizeObserver = null
  completionProvider?.dispose()
  completionProvider = null
  if (layoutFrame) window.cancelAnimationFrame(layoutFrame)
  layoutFrame = 0
  editor?.dispose()
  editor = null
})
</script>

<template>
  <div ref="host" class="monaco-host" :style="{ height: props.height }"></div>
</template>
