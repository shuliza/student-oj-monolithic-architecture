<script setup lang="ts">
import * as monaco from 'monaco-editor'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useThemeStore } from '@/stores/theme'

const model = defineModel<string>({ required: true })
const emit = defineEmits<{ ready: [] }>()
const props = withDefaults(
  defineProps<{
    height?: string
  }>(),
  {
    height: '420px'
  }
)
const host = ref<HTMLElement | null>(null)
const theme = useThemeStore()
let editor: monaco.editor.IStandaloneCodeEditor | null = null
let resizeObserver: ResizeObserver | null = null
let layoutFrame = 0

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
    padding: { top: 14, bottom: 14 }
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
  if (layoutFrame) window.cancelAnimationFrame(layoutFrame)
  layoutFrame = 0
  editor?.dispose()
  editor = null
})
</script>

<template>
  <div ref="host" class="monaco-host" :style="{ height: props.height }"></div>
</template>
