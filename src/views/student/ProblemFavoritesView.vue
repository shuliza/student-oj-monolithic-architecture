<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Star } from '@element-plus/icons-vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import ProblemFavoriteButton from '@/components/ProblemFavoriteButton.vue'
import { problemApi } from '@/api'
import type { ProblemFavoritePage } from '@/types'

const items = ref<ProblemFavoritePage['items']>([])
const cursor = ref<number | null>(null)
const loading = ref(false)
const failed = ref(false)
const difficultyLabel: Record<string, string> = { EASY: '简单', MEDIUM: '中等', HARD: '困难' }

async function loadMore() {
  if (loading.value) return
  loading.value = true
  failed.value = false
  try {
    const page = await problemApi.favorites(cursor.value ?? undefined)
    items.value.push(...page.items)
    cursor.value = page.nextCursor
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

function removeFavorite(problemId: number) {
  items.value = items.value.filter((item) => item.id !== problemId)
  if (!items.value.length && cursor.value !== null) loadMore()
}

onMounted(loadMore)
</script>

<template>
  <div class="page">
    <PageHeader title="我的收藏" />
    <el-card v-loading="loading" class="section-card favorites-card">
      <ul v-if="items.length" class="favorites-list">
        <li v-for="item in items" :key="item.id" class="favorites-row">
          <router-link class="problem-link" :to="`/student/editor/${item.id}`">{{ item.id }}. {{ item.title }}</router-link>
          <ProblemFavoriteButton
            :problem-id="item.id"
            :model-value="true"
            @update:model-value="removeFavorite(item.id)"
          />
          <span class="difficulty">{{ difficultyLabel[item.difficulty] }}</span>
        </li>
      </ul>
      <EmptyState
        v-else-if="!loading && !failed && cursor === null"
        description="还没有收藏的题目"
      >
        <template #icon>
          <el-icon><Star /></el-icon>
        </template>
        <template #action>
          <router-link to="/student/problems" class="browse-link">浏览题库</router-link>
        </template>
      </EmptyState>
      <div v-if="failed || cursor !== null" class="favorites-footer">
        <el-button :loading="loading" @click="loadMore">{{ failed ? '重试加载' : '加载更多' }}</el-button>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.favorites-card {
  min-height: 120px;
}

.favorites-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.favorites-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 56px;
}

.favorites-row + .favorites-row {
  border-top: 1px solid var(--color-border);
}

.problem-link {
  min-width: 0;
  padding-block: var(--space-2);
  color: var(--color-text-strong);
  font-weight: 650;
  overflow-wrap: anywhere;
}

.problem-link:hover,
.browse-link {
  color: var(--color-primary);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.difficulty {
  margin-inline-start: auto;
  color: var(--color-muted);
  white-space: nowrap;
}

.favorites-footer {
  display: flex;
  justify-content: center;
  padding-top: var(--space-3);
}
</style>
