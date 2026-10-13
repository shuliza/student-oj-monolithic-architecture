<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Bell, Delete, Edit, Plus } from '@element-plus/icons-vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import { teacherApi } from '@/api'
import { renderMarkdown } from '@/utils/markdown'
import type { Notification } from '@/types'

const rows = ref<Notification[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const editingId = ref<number | null>(null)
const form = ref({ title: '', content: '', status: 'DRAFT', publishAt: '' })
const preview = computed(() => renderMarkdown(form.value.content))

async function load() {
  loading.value = true
  try { rows.value = await teacherApi.notifications() } finally { loading.value = false }
}
function openCreate() {
  editingId.value = null
  form.value = { title: '', content: '', status: 'DRAFT', publishAt: '' }
  dialogVisible.value = true
}
function openEdit(row: Notification) {
  editingId.value = row.id
  form.value = { title: row.title, content: row.content, status: row.status, publishAt: row.publishAt ? row.publishAt.slice(0, 16) : '' }
  dialogVisible.value = true
}
async function save() {
  if (!form.value.title.trim() || !form.value.content.trim()) return ElMessage.warning('请输入通知标题和内容')
  if (form.value.status === 'SCHEDULED' && !form.value.publishAt) return ElMessage.warning('请选择发布时间')
  saving.value = true
  try {
    // Keep the ISO `T` separator.  Jackson's LocalDateTime parser accepts
    // `YYYY-MM-DDTHH:mm:ss`; replacing it with a space made scheduled
    // notifications fail with HTTP 400 while immediate publishing worked.
    const payload = { ...form.value, publishAt: form.value.publishAt ? `${form.value.publishAt}:00` : undefined }
    if (editingId.value) await teacherApi.updateNotification(editingId.value, payload)
    else await teacherApi.createNotification(payload)
    ElMessage.success('通知已保存')
    dialogVisible.value = false
    await load()
  } finally { saving.value = false }
}
async function remove(row: Notification) {
  try {
    await ElMessageBox.confirm(`确认删除通知「${row.title}」？`, '删除确认', { type: 'warning' })
    await teacherApi.deleteNotification(row.id)
    ElMessage.success('通知已删除')
    await load()
  } catch {}
}
function statusLabel(status: Notification['status']) { return status === 'PUBLISHED' ? '已发布' : status === 'SCHEDULED' ? '定时发布' : '草稿' }
onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="通知栏" subtitle="用 Markdown 发布学习安排、系统公告和课堂提醒。">
      <template #actions><el-button type="primary" :icon="Plus" @click="openCreate">新建通知</el-button></template>
    </PageHeader>
    <el-card class="section-card" v-loading="loading">
      <el-table :data="rows" empty-text="还没有通知">
        <el-table-column prop="title" label="标题" min-width="240" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="110"><template #default="{ row }"><el-tag :type="row.status === 'PUBLISHED' ? 'success' : row.status === 'SCHEDULED' ? 'warning' : 'info'">{{ statusLabel(row.status) }}</el-tag></template></el-table-column>
        <el-table-column prop="publishAt" label="发布时间" width="190" />
        <el-table-column label="操作" width="150"><template #default="{ row }"><el-button link type="primary" :icon="Edit" @click="openEdit(row)">编辑</el-button><el-button link type="danger" :icon="Delete" @click="remove(row)">删除</el-button></template></el-table-column>
      </el-table>
    </el-card>
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑通知' : '新建通知'" width="900px" destroy-on-close>
      <el-form :model="form" label-width="90px">
        <el-form-item label="通知标题" required><el-input v-model="form.title" maxlength="200" show-word-limit /></el-form-item>
        <el-form-item label="发布方式"><el-radio-group v-model="form.status"><el-radio value="DRAFT">保存草稿</el-radio><el-radio value="PUBLISHED">立即发布</el-radio><el-radio value="SCHEDULED">定时发布</el-radio></el-radio-group></el-form-item>
        <el-form-item v-if="form.status === 'SCHEDULED'" label="发布时间"><el-date-picker v-model="form.publishAt" type="datetime" value-format="YYYY-MM-DDTHH:mm" format="YYYY-MM-DD HH:mm" placeholder="选择发布时间" /></el-form-item>
        <el-form-item label="通知内容" required>
          <div class="editor-grid"><el-input v-model="form.content" type="textarea" :rows="13" placeholder="支持 Markdown，例如 **重点提醒**、列表、代码块和链接" /><div class="preview"><div class="preview-label">预览</div><div class="markdown-body" v-html="preview"></div></div></div>
        </el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible = false">取消</el-button><el-button type="primary" :loading="saving" @click="save">保存</el-button></template>
    </el-dialog>
  </div>
</template>

<style scoped>
.editor-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 14px; width: 100%; }
.preview { min-height: 300px; padding: 12px 14px; overflow: auto; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface-2); }
.preview-label { margin-bottom: 8px; color: var(--color-muted); font-size: 12px; }
.markdown-body :deep(p) { margin: 0 0 10px; line-height: 1.65; }
.markdown-body :deep(pre) { padding: 10px; overflow: auto; border-radius: 6px; background: var(--color-surface-3); }
.markdown-body :deep(table) { width: 100%; border-collapse: collapse; }
.markdown-body :deep(th), .markdown-body :deep(td) { padding: 6px 8px; border: 1px solid var(--color-border-strong); text-align: left; }
@media (max-width: 720px) { .editor-grid { grid-template-columns: 1fr; } }
</style>
