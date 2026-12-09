<script setup lang="ts">
import { computed, ref } from 'vue'
import { Star, StarFilled } from '@element-plus/icons-vue'
import { problemApi } from '@/api'

const props = withDefaults(
  defineProps<{
    problemId: number
    modelValue?: boolean
  }>(),
  {
    modelValue: false
  }
)
const emit = defineEmits<{ 'update:modelValue': [value: boolean] }>()

const busy = ref(false)
const label = computed(() => (props.modelValue ? '取消收藏' : '收藏题目'))

async function toggle() {
  if (busy.value) return
  const next = !props.modelValue
  busy.value = true
  try {
    await problemApi.setFavorite(props.problemId, next)
    emit('update:modelValue', next)
  } catch {
    // 失败时保持原状态，错误提示由 http 拦截器统一处理
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <button
    type="button"
    class="favorite-button"
    :class="{ 'is-favorited': props.modelValue }"
    :aria-label="label"
    :title="label"
    :aria-pressed="props.modelValue"
    :disabled="busy"
    @click.stop="toggle"
  >
    <el-icon aria-hidden="true">
      <StarFilled v-if="props.modelValue" />
      <Star v-else />
    </el-icon>
  </button>
</template>

<style scoped>
.favorite-button {
  display: inline-grid;
  place-items: center;
  flex: 0 0 auto;
  width: 36px;
  height: 36px;
  padding: 0;
  border: 0;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--workspace-muted, var(--color-muted));
  font-size: 21px;
  cursor: pointer;
}

.favorite-button:hover {
  background: var(--color-surface-3);
}

.favorite-button:focus-visible {
  outline: 2px solid currentColor;
  outline-offset: 2px;
}

.favorite-button.is-favorited {
  color: var(--color-warning);
}

.favorite-button.is-favorited :deep(path) {
  fill: #f6c64c;
  stroke: currentColor;
  stroke-width: 32;
}

.favorite-button:disabled {
  cursor: wait;
}
</style>
