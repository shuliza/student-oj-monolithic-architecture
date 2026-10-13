<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import StatusTag from '@/components/ui/StatusTag.vue'
import { problemAdminApi } from '@/api'
import type { ProblemAdmin, ProblemSavePayload } from '@/types'
import { renderMarkdown } from '@/utils/markdown'

const problems = ref<ProblemAdmin[]>([])
const keyword = ref('')
const loading = ref(false)
const importing = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
let searchTimer: number | undefined

const dialogVisible = ref(false)
const dialogTitle = ref('新增题目')
const editingId = ref<number | null>(null)
const saving = ref(false)

const emptyForm = (): ProblemSavePayload => ({
  title: '',
  difficulty: 'EASY',
  tags: [],
  description: '',
  sampleInput: '',
  sampleOutput: '',
  answerSql: '',
  testcases: ['', '', ''],
  status: 1
})
const form = ref<ProblemSavePayload>(emptyForm())
const tagsText = ref('')
const descriptionPreview = computed(() => renderMarkdown(form.value.description))

const fetchProblems = async () => {
  loading.value = true
  try {
    const result = await problemAdminApi.page({
      page: page.value,
      size: pageSize.value,
      keyword: keyword.value.trim() || undefined
    })
    if (!result.items.length && result.total > 0 && page.value > 1) {
      page.value = Math.max(1, Math.ceil(result.total / pageSize.value))
      return await fetchProblems()
    }
    problems.value = result.items
    total.value = result.total
  } finally {
    loading.value = false
  }
}

watch(keyword, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => {
    page.value = 1
    void fetchProblems()
  }, 300)
})

onBeforeUnmount(() => window.clearTimeout(searchTimer))

const openCreateDialog = () => {
  dialogTitle.value = '新增题目'
  editingId.value = null
  form.value = emptyForm()
  tagsText.value = ''
  dialogVisible.value = true
}

const openEditDialog = async (row: ProblemAdmin) => {
  dialogTitle.value = '编辑题目'
  editingId.value = row.id
  const detail = await problemAdminApi.detail(row.id)
  form.value = {
    title: detail.title,
    difficulty: detail.difficulty,
    tags: detail.tags ?? [],
    description: detail.description ?? '',
    sampleInput: detail.sampleInput ?? '',
    sampleOutput: detail.sampleOutput ?? '',
    answerSql: detail.answerSql ?? '',
    testcases: detail.testcases?.length ? detail.testcases : [''],
    status: detail.status ?? 1
  }
  tagsText.value = (detail.tags ?? []).join(',')
  dialogVisible.value = true
}

const addTestcase = () => {
  if (form.value.testcases.length >= 3) return
  form.value.testcases.push('')
}

const removeTestcase = (index: number) => {
  if (form.value.testcases.length <= 1) {
    ElMessage.warning('至少保留一个测试用例')
    return
  }
  form.value.testcases.splice(index, 1)
}

const submitForm = async () => {
  form.value.tags = tagsText.value.split(',').map((t) => t.trim()).filter(Boolean)
  if (!form.value.title.trim()) {
    ElMessage.warning('请输入题目标题')
    return
  }
  if (!form.value.answerSql.trim()) {
    ElMessage.warning('请输入参考答案 SQL')
    return
  }
  const testcases = form.value.testcases
  if (testcases.length < 1 || testcases.length > 3) {
    ElMessage.warning('题目须配置 1 至 3 个测试集，上线时必须有 3 个')
    return
  }
  if (form.value.status === 1 && testcases.length !== 3) {
    ElMessage.warning('上线题目必须配置基础测试集和两个边界测试集，共 3 个')
    return
  }
  if (testcases.some((t) => !t.trim())) {
    ElMessage.warning('请填写每个测试集的建表与造数据 SQL，草稿可移除暂未设计的边界测试集')
    return
  }
  saving.value = true
  try {
    if (editingId.value) {
      await problemAdminApi.update(editingId.value, form.value)
      ElMessage.success('题目已更新')
    } else {
      await problemAdminApi.create(form.value)
      ElMessage.success('题目已创建')
    }
    dialogVisible.value = false
    await fetchProblems()
  } finally {
    saving.value = false
  }
}

const deleteProblem = async (row: ProblemAdmin) => {
  try {
    await ElMessageBox.confirm(`确认删除题目「${row.title}」？删除后学生端将不可见。`, '删除确认', { type: 'warning' })
    await problemAdminApi.remove(row.id)
    ElMessage.success('题目已删除')
    await fetchProblems()
  } catch {}
}

const downloadBlob = (blob: Blob, filename: string) => {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

const handleTemplateExport = async () => {
  try {
    const blob = await problemAdminApi.exportTemplate()
    downloadBlob(blob, 'problem-template.xlsx')
    ElMessage.success('模板已下载')
  } catch {
    ElMessage.error('模板下载失败')
  }
}

const handleImport = () => {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = '.xlsx,.xls'
  input.onchange = async () => {
    const file = input.files?.[0]
    if (!file) return
    importing.value = true
    try {
      const result = await problemAdminApi.importProblems(file)
      ElMessage.success(`成功导入 ${result.imported} 道题目`)
      await fetchProblems()
    } catch {
      ElMessage.error('导入失败')
    } finally {
      importing.value = false
    }
  }
  input.click()
}

const difficultyLabel = (value: string) =>
  value === 'EASY' ? '简单' : value === 'MEDIUM' ? '中等' : value === 'HARD' ? '困难' : value

onMounted(fetchProblems)
</script>

<!-- PLACEHOLDER_TEMPLATE -->
<template>
  <div class="page">
    <div class="toolbar">
      <div>
        <h1 class="page-title">题库管理</h1>
        <p class="page-subtitle">维护题目、标签、测试用例和标准答案。</p>
      </div>
      <div class="toolbar">
        <el-input v-model="keyword" placeholder="输入序号或题目名称" clearable style="width: 240px" @keyup.enter="fetchProblems" />
        <el-button @click="handleTemplateExport">下载模板</el-button>
        <el-button :loading="importing" @click="handleImport">导入题目</el-button>
        <el-button type="primary" @click="openCreateDialog">新增题目</el-button>
      </div>
    </div>
    <el-card class="section-card">
      <el-table :data="problems" v-loading="loading">
        <el-table-column prop="id" label="序号" width="90" />
        <el-table-column prop="title" label="题目" min-width="220" />
        <el-table-column label="难度" width="110">
          <template #default="{ row }">{{ difficultyLabel(row.difficulty) }}</template>
        </el-table-column>
        <el-table-column label="标签" min-width="180">
          <template #default="{ row }">
            <el-tag v-for="tag in row.tags" :key="tag" class="tag">{{ tag }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="测试用例" width="100">
          <template #default="{ row }">{{ row.testcases?.length || 0 }}</template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'">{{ row.status === 1 ? '已上线' : '已下线' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button type="primary" link @click="openEditDialog(row)">编辑</el-button>
            <el-button type="danger" link @click="deleteProblem(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pager">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 40, 80]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="fetchProblems"
          @size-change="() => { page = 1; fetchProblems() }"
        />
      </div>
    </el-card>

    <!-- PLACEHOLDER_DIALOG -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="760px" top="6vh" destroy-on-close>
      <el-form :model="form" label-width="92px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" placeholder="请输入题目标题" />
        </el-form-item>
        <el-form-item label="难度">
          <el-radio-group v-model="form.difficulty">
            <el-radio-button value="EASY">简单</el-radio-button>
            <el-radio-button value="MEDIUM">中等</el-radio-button>
            <el-radio-button value="HARD">困难</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="tagsText" placeholder="多个标签用英文逗号分隔，如 SELECT,WHERE" />
        </el-form-item>
        <el-form-item label="题目描述（Markdown）">
          <div class="markdown-editor">
            <el-input
              v-model="form.description"
              type="textarea"
              :rows="8"
              placeholder="支持 Markdown：标题、列表、表格和代码块，例如 `SELECT * FROM student;`"
            />
            <div v-if="form.description.trim()" class="markdown-preview">
              <div class="markdown-preview-title">预览</div>
              <div class="problem-markdown" v-html="descriptionPreview"></div>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="输入结构">
          <el-input v-model="form.sampleInput" type="textarea" :rows="2" placeholder="如 student(id, name), score(student_id, course, score)" />
        </el-form-item>
        <el-form-item label="期望输出">
          <el-input v-model="form.sampleOutput" type="textarea" :rows="2" placeholder="如 name | course | score" />
        </el-form-item>
        <el-form-item label="参考答案" required>
          <el-input v-model="form.answerSql" type="textarea" :rows="3" placeholder="标准答案 SQL，判题以其结果集为准" />
        </el-form-item>
        <el-form-item label="测试集" required>
          <div style="width: 100%">
            <p class="testcase-help">运行只执行第一个基础测试集；提交执行全部三个测试集。上线前请为题目设计两个不同的边界测试集，并确认参考答案在每个测试集上均正确。下线草稿允许保存 1 至 3 个非空测试集。</p>
            <div v-for="(tc, index) in form.testcases" :key="index" class="testcase-item">
              <div class="testcase-head">
                <span>{{ index === 0 ? '基础测试集（运行 + 提交）' : `边界测试集 ${index}（仅提交）` }}</span>
                <el-button type="danger" link size="small" @click="removeTestcase(index)">移除</el-button>
              </div>
              <el-input v-model="form.testcases[index]" type="textarea" :rows="3" placeholder="CREATE TABLE ...; INSERT INTO ... ;" />
            </div>
            <el-button type="primary" link :disabled="form.testcases.length >= 3" @click="addTestcase">+ 添加边界测试集</el-button>
          </div>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" :active-value="1" :inactive-value="0" active-text="上线" inactive-text="下线" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.tag {
  margin-right: 6px;
}
.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}
.testcase-item {
  margin-bottom: 12px;
}
.testcase-help { margin: 0 0 12px; color: var(--color-muted); font-size: 12px; line-height: 1.6; }
.testcase-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}
.markdown-editor {
  width: 100%;
}
.markdown-preview {
  margin-top: 10px;
  padding: 12px;
  border: 1px solid var(--color-border);
  border-radius: 6px;
  background: var(--color-surface-2);
}
.markdown-preview-title {
  margin-bottom: 8px;
  color: var(--color-muted);
  font-size: 12px;
}
.problem-markdown :deep(p) {
  margin: 0 0 8px;
  line-height: 1.7;
}
.problem-markdown :deep(pre) {
  overflow: auto;
  padding: 10px;
  background: var(--color-surface-3);
  border-radius: 4px;
}
.problem-markdown :deep(table) {
  width: 100%;
  border-collapse: collapse;
}
.problem-markdown :deep(th),
.problem-markdown :deep(td) {
  padding: 6px 8px;
  border: 1px solid var(--color-border);
  text-align: left;
}
</style>
