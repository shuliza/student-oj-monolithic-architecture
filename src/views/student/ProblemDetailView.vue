<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { EditPen } from '@element-plus/icons-vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import ProblemFavoriteButton from '@/components/ProblemFavoriteButton.vue'
import { problemApi } from '@/api'
import type { Problem } from '@/types'
import { renderMarkdown } from '@/utils/markdown'

const route = useRoute()
const router = useRouter()
const problem = ref<Problem | null>(null)
const descriptionHtml = computed(() => renderMarkdown(problem.value?.description))

onMounted(async () => {
  problem.value = await problemApi.detail(Number(route.params.id))
})
</script>

<template>
  <div v-if="problem" class="page">
    <PageHeader :title="problem.title" :subtitle="`难度：${problem.difficulty} / 通过率：${problem.passRate}%`">
      <template #actions>
        <ProblemFavoriteButton :key="problem.id" v-model="problem.favorited" :problem-id="problem.id" />
        <el-button type="primary" :icon="EditPen" @click="router.push(`/student/editor/${problem.id}`)">打开 SQL 编辑器</el-button>
      </template>
    </PageHeader>
    <el-card class="section-card">
      <h2 class="card-title">题目描述</h2>
      <div class="problem-html" v-html="descriptionHtml"></div>
      <el-divider />
      <h3>输入结构</h3>
      <el-input :model-value="problem.sampleInput" type="textarea" :rows="3" readonly />
      <h3>期望输出</h3>
      <el-input :model-value="problem.sampleOutput" type="textarea" :rows="3" readonly />
    </el-card>
  </div>
</template>

<style scoped>
.problem-html :deep(pre) {
  padding: 12px;
  overflow: auto;
  border-radius: 6px;
  background: #f6f8fa;
  line-height: 1.7;
}

.problem-html :deep(table) {
  width: 100%;
  margin: 14px 0;
  border-collapse: collapse;
  font-size: 13px;
  overflow: hidden;
}

.problem-html :deep(th),
.problem-html :deep(td) {
  padding: 8px 10px;
  border: 1px solid var(--color-border);
  text-align: left;
  vertical-align: top;
}

.problem-html :deep(th) {
  color: var(--color-text);
  background: var(--color-surface-2);
  font-weight: 650;
}

.problem-html :deep(p) {
  margin: 0 0 12px;
  line-height: 1.75;
}

.problem-html :deep(ul),
.problem-html :deep(ol) {
  padding-left: 24px;
  line-height: 1.75;
}

.problem-html :deep(code) {
  padding: 2px 5px;
  border-radius: 4px;
  background: #eef2f7;
}

</style>
