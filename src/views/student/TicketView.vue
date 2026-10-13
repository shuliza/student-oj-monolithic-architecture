<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ChatLineSquare, Clock, Picture, Plus, Refresh, UploadFilled } from '@element-plus/icons-vue'
import type { UploadFile, UploadUserFile } from 'element-plus'
import PageHeader from '@/components/ui/PageHeader.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { ticketApi } from '@/api'
import type { Ticket, TicketPriority, TicketStatus } from '@/types'

const priorityOptions: Array<{ value: TicketPriority; label: string; tone: string; description: string }> = [
  { value: 'SEVERE', label: '严重', tone: 'danger', description: '功能不可用、数据异常或影响多数同学' },
  { value: 'MODERATE', label: '中度', tone: 'warning', description: '主要功能受影响，但仍有临时办法' },
  { value: 'SUGGESTION', label: '建议', tone: 'info', description: '体验优化、功能建议或一般反馈' }
]
const statusOptions: Array<{ value: TicketStatus; label: string; type: 'success' | 'warning' | 'danger' | 'info' }> = [
  { value: 'UNREVIEWED', label: '未审核', type: 'info' },
  { value: 'PLANNED', label: '计划解决', type: 'warning' },
  { value: 'IN_PROGRESS', label: '解决中', type: 'warning' },
  { value: 'REJECTED', label: '已驳回', type: 'danger' },
  { value: 'RESOLVED', label: '已解决', type: 'success' }
]
const statusLabel = (status?: TicketStatus) => statusOptions.find((item) => item.value === status)?.label ?? status ?? '未标记'
const statusType = (status?: TicketStatus) => statusOptions.find((item) => item.value === status)?.type ?? 'info'
const priorityLabel = (priority?: TicketPriority) => priorityOptions.find((item) => item.value === priority)?.label ?? priority ?? '建议'
const priorityType = (priority?: TicketPriority) => priorityOptions.find((item) => item.value === priority)?.tone ?? 'info'
const formatDate = (value?: string) => value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '—'

const tickets = ref<Ticket[]>([])
const route = useRoute()
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(false)
const loadError = ref(false)
const submitting = ref(false)
const dialogVisible = ref(false)
const detailVisible = ref(false)
const detailLoading = ref(false)
const detailError = ref(false)
const selectedTicket = ref<Ticket | null>(null)
const activeTicket = ref<Ticket | null>(null)
const form = ref({ title: '', content: '', severity: 'SUGGESTION' as TicketPriority })
const uploadFiles = ref<UploadUserFile[]>([])
const selectedFiles = ref<File[]>([])
const attachmentSources = ref<Record<string, string>>({})
const attachmentErrors = ref<Record<string, boolean>>({})
const clearAttachmentSources = () => {
  Object.values(attachmentSources.value).forEach((source) => URL.revokeObjectURL(source))
  attachmentSources.value = {}
}

const fetchTickets = async () => {
  loading.value = true
  loadError.value = false
  try {
    const result = await ticketApi.mine({ page: page.value, size })
    tickets.value = result.items
    total.value = result.total
  } catch {
    loadError.value = true
  } finally {
    loading.value = false
  }
}
const resetForm = () => {
  form.value = { title: '', content: '', severity: 'SUGGESTION' }
  uploadFiles.value = []
  selectedFiles.value = []
}
const openCreate = () => {
  resetForm()
  dialogVisible.value = true
}
const handleUploadChange = (file: UploadFile, files: UploadFile[]) => {
  const raw = file.raw
  if (raw && (!['image/png', 'image/jpeg', 'image/gif', 'image/webp', 'image/bmp'].includes(raw.type) || raw.size > 10 * 1024 * 1024)) {
    ElMessage.warning('仅支持 PNG、JPG、GIF、WEBP、BMP 图片，单张不超过 10MB')
    uploadFiles.value = files.filter((item) => item.uid !== file.uid)
    selectedFiles.value = uploadFiles.value.flatMap((item) => item.raw ? [item.raw] : [])
    return
  }
  const totalBytes = files.reduce((total, item) => total + (item.raw?.size ?? 0), 0)
  if (totalBytes > 30 * 1024 * 1024) {
    ElMessage.warning('截图总大小不能超过 30MB')
    uploadFiles.value = files.filter((item) => item.uid !== file.uid)
    selectedFiles.value = uploadFiles.value.flatMap((item) => item.raw ? [item.raw] : [])
    return
  }
  uploadFiles.value = files
  selectedFiles.value = files.flatMap((item) => item.raw ? [item.raw] : [])
}
const handleUploadRemove = (_file: UploadFile, files: UploadFile[]) => {
  uploadFiles.value = files
  selectedFiles.value = files.flatMap((item) => item.raw ? [item.raw] : [])
}
const submitTicket = async () => {
  if (!form.value.title.trim()) return ElMessage.warning('请填写工单标题')
  if (!form.value.content.trim()) return ElMessage.warning('请描述你遇到的问题或建议')
  submitting.value = true
  try {
    await ticketApi.create({
      title: form.value.title.trim(),
      content: form.value.content,
      severity: form.value.severity,
      files: selectedFiles.value
    })
    ElMessage.success('工单已提交，教师审核后会更新处理状态')
    dialogVisible.value = false
    page.value = 1
    await fetchTickets()
  } finally {
    submitting.value = false
  }
}
const openDetail = async (row: Ticket) => {
  detailVisible.value = true
  detailLoading.value = true
  detailError.value = false
  selectedTicket.value = row
  activeTicket.value = null
  clearAttachmentSources()
  try {
    const detail = await ticketApi.detail(row.id)
    if (!detail) throw new Error('工单详情为空')
    activeTicket.value = detail
    attachmentErrors.value = {}
    await Promise.all((detail.attachments ?? []).map(loadAttachment))
  } catch {
    detailError.value = true
  } finally {
    detailLoading.value = false
  }
}
const attachmentKey = (attachment: { id: number; downloadUrl: string }) => String(attachment.id)
const loadAttachment = async (attachment: { id: number; downloadUrl: string }) => {
  const key = attachmentKey(attachment)
  if (attachmentSources.value[key]) return attachmentSources.value[key]
  // URLs returned by the API are requested through the authenticated Axios client.
  // This keeps private screenshots out of an unauthenticated browser request.
  try {
    const blob = await ticketApi.attachment(attachment.downloadUrl)
    const source = URL.createObjectURL(blob)
    attachmentSources.value = { ...attachmentSources.value, [key]: source }
    return source
  } catch {
    attachmentErrors.value = { ...attachmentErrors.value, [key]: true }
    return ''
  }
}
const attachmentSource = (attachment: { id: number; downloadUrl: string }) => attachmentSources.value[attachmentKey(attachment)] ?? ''
const handlePageChange = (value: number) => {
  page.value = value
  fetchTickets()
}
onMounted(async () => {
  await fetchTickets()
  const ticketId = Number(route.query.ticketId)
  const target = Number.isInteger(ticketId) && ticketId > 0 ? tickets.value.find((ticket) => ticket.id === ticketId) : undefined
  if (Number.isInteger(ticketId) && ticketId > 0) await openDetail(target ?? ({ id: ticketId } as Ticket))
})
onUnmounted(clearAttachmentSources)
</script>

<template>
  <div class="page ticket-page">
    <PageHeader title="反馈工单" subtitle="遇到问题或有改进建议，可以在这里告诉教师。">
      <template #actions><el-button type="primary" :icon="Plus" @click="openCreate">提交工单</el-button></template>
    </PageHeader>

    <section class="ticket-notice">
      <div class="notice-icon"><el-icon><ChatLineSquare /></el-icon></div>
      <div><strong>每一条反馈都会被认真处理</strong><p>请尽量说明复现步骤、期望结果和实际结果；截图能帮助教师更快定位问题。</p></div>
    </section>

    <div class="toolbar ticket-toolbar">
      <div class="toolbar-left"><span class="filter-label">我的工单</span></div>
      <el-button text :icon="Refresh" @click="fetchTickets">刷新</el-button>
    </div>

    <el-card class="section-card" v-loading="loading">
      <div v-if="loadError" class="load-error"><span>工单列表加载失败</span><el-button type="primary" text @click="fetchTickets">重试</el-button></div>
      <div v-if="tickets.length" class="ticket-list">
        <article v-for="ticket in tickets" :key="ticket.id" class="ticket-row" tabindex="0" @click="openDetail(ticket)" @keydown.enter="openDetail(ticket)">
          <div class="ticket-row-main"><div class="ticket-id">#{{ ticket.id }}</div><h3>{{ ticket.title }}</h3><p>{{ ticket.content }}</p></div>
          <div class="ticket-row-meta"><el-tag size="small" :type="priorityType(ticket.severity)">{{ priorityLabel(ticket.severity) }}</el-tag><el-tag size="small" :type="statusType(ticket.status)">{{ statusLabel(ticket.status) }}</el-tag><time><el-icon><Clock /></el-icon>{{ formatDate(ticket.updatedAt ?? ticket.createdAt) }}</time></div>
        </article>
      </div>
      <EmptyState v-else-if="!loadError" description="还没有提交过工单" min-height="260px"><template #action><el-button type="primary" :icon="Plus" @click="openCreate">提交第一条反馈</el-button></template></EmptyState>
      <el-pagination v-if="total > size" class="ticket-pagination" layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" @current-change="handlePageChange" />
    </el-card>

    <el-dialog v-model="dialogVisible" title="提交反馈工单" width="680px" destroy-on-close>
      <el-form label-position="top" class="ticket-form">
        <el-form-item label="标题" required><el-input v-model="form.title" maxlength="200" show-word-limit placeholder="例如：第 12 题执行时报错" /></el-form-item>
        <el-form-item label="反馈类型"><div class="priority-grid"><button v-for="item in priorityOptions" :key="item.value" type="button" class="priority-option" :class="[{ selected: form.severity === item.value }, `priority-${item.tone}`]" @click="form.severity = item.value"><span class="priority-dot"></span><span><strong>{{ item.label }}</strong><small>{{ item.description }}</small></span></button></div></el-form-item>
        <el-form-item label="问题描述" required><el-input v-model="form.content" type="textarea" :rows="8" maxlength="100000" show-word-limit resize="vertical" placeholder="请描述复现步骤、实际结果和期望结果。支持换行，不需要使用 Markdown。" /></el-form-item>
        <el-form-item label="截图（可选）"><el-upload v-model:file-list="uploadFiles" action="#" list-type="picture-card" :auto-upload="false" accept="image/png,image/jpeg,image/gif,image/webp,image/bmp" :limit="5" :on-change="handleUploadChange" :on-remove="handleUploadRemove" :on-exceed="() => ElMessage.warning('最多上传 5 张截图')"><el-icon><UploadFilled /></el-icon></el-upload><p class="field-help"><el-icon><Picture /></el-icon>支持 PNG、JPG、GIF、WEBP、BMP，最多 5 张，每张不超过 10MB。</p></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialogVisible = false">取消</el-button><el-button type="primary" :loading="submitting" @click="submitTicket">提交工单</el-button></template>
    </el-dialog>

    <el-drawer v-model="detailVisible" title="工单详情" size="min(680px, 100%)">
      <div v-if="detailError" class="detail-failure"><el-empty description="工单详情加载失败" /><el-button type="primary" :icon="Refresh" @click="selectedTicket && openDetail(selectedTicket)">重试</el-button></div>
      <div v-loading="detailLoading" class="ticket-detail" v-if="activeTicket">
        <div class="detail-heading"><div><span class="ticket-id">#{{ activeTicket.id }}</span><h2>{{ activeTicket.title }}</h2></div><div class="detail-tags"><el-tag :type="priorityType(activeTicket.severity)">{{ priorityLabel(activeTicket.severity) }}</el-tag><el-tag :type="statusType(activeTicket.status)">{{ statusLabel(activeTicket.status) }}</el-tag></div></div>
        <div class="detail-date">提交于 {{ formatDate(activeTicket.createdAt) }}<span v-if="activeTicket.updatedAt"> · 最近更新 {{ formatDate(activeTicket.updatedAt) }}</span></div>
        <section class="detail-section"><h3>问题描述</h3><div class="plain-text">{{ activeTicket.content }}</div></section>
        <section v-if="activeTicket.attachments?.length" class="detail-section"><h3>截图</h3><div class="attachment-grid"><div v-for="attachment in activeTicket.attachments" :key="attachmentKey(attachment)" class="attachment"><a v-if="attachmentSource(attachment)" :href="attachmentSource(attachment)" target="_blank" rel="noreferrer"><img :src="attachmentSource(attachment)" :alt="attachment.originalName" /></a><button v-else type="button" class="attachment-placeholder" @click="loadAttachment(attachment)">{{ attachmentErrors[attachmentKey(attachment)] ? '加载失败，点击重试' : '截图加载中' }}</button><span>{{ attachment.originalName }}</span></div></div></section>
        <section v-if="activeTicket.handlingDescription" class="detail-section"><h3>教师备注</h3><div class="plain-text note">{{ activeTicket.handlingDescription }}</div></section>
        <section class="detail-section"><h3>处理进度</h3><el-timeline v-if="activeTicket.history?.length"><el-timeline-item v-for="event in activeTicket.history" :key="event.id" :timestamp="formatDate(event.createdAt)" placement="top"><strong>{{ event.fromStatus ? `${statusLabel(event.fromStatus)} → ` : '' }}{{ statusLabel(event.toStatus) }}</strong><p v-if="event.note" class="timeline-note">{{ event.note }}</p><small v-if="event.changedByName">{{ event.changedByName }}</small></el-timeline-item></el-timeline><p v-else class="muted">工单提交后会显示处理进度。</p></section>
      </div>
    </el-drawer>
  </div>
</template>

<style scoped>
.ticket-notice { display: flex; align-items: flex-start; gap: var(--space-3); padding: 16px 18px; border: 1px solid color-mix(in srgb, var(--color-primary) 20%, var(--color-border)); border-radius: var(--radius-lg); background: var(--color-primary-soft); color: var(--color-text); }
.notice-icon { display: grid; place-items: center; width: 34px; height: 34px; flex: 0 0 34px; border-radius: var(--radius-md); background: var(--color-primary); color: var(--color-on-primary); font-size: 18px; }
.ticket-notice strong { color: var(--color-text-strong); }.ticket-notice p { margin-top: 2px; color: var(--color-muted); font-size: var(--text-sm); }
.ticket-toolbar { padding-top: 2px; }.toolbar-left { display: flex; align-items: center; gap: var(--space-4); flex-wrap: wrap; }.filter-label { color: var(--color-text-strong); font-weight: 700; }
.ticket-list { display: flex; flex-direction: column; }.ticket-row { display: flex; align-items: center; justify-content: space-between; gap: var(--space-5); padding: 18px 4px; border-bottom: 1px solid var(--color-border); cursor: pointer; }.ticket-row:first-child { padding-top: 2px; }.ticket-row:last-child { border-bottom: 0; padding-bottom: 2px; }.ticket-row:hover { background: var(--color-surface-2); }.ticket-row:focus-visible { outline-offset: -2px; }.ticket-row-main { min-width: 0; }.ticket-id { color: var(--color-primary); font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 700; }.ticket-row h3 { margin-top: 3px; overflow: hidden; color: var(--color-text-strong); font-size: var(--text-md); text-overflow: ellipsis; white-space: nowrap; }.ticket-row p { max-width: 700px; margin-top: 4px; overflow: hidden; color: var(--color-muted); text-overflow: ellipsis; white-space: nowrap; }.ticket-row-meta { display: flex; align-items: center; justify-content: flex-end; gap: var(--space-2); flex: 0 0 auto; }.ticket-row-meta time { display: flex; align-items: center; gap: 4px; color: var(--color-muted); font-size: var(--text-xs); white-space: nowrap; }.ticket-pagination { justify-content: flex-end; margin-top: var(--space-5); }
.load-error { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 12px; border-radius: var(--radius-md); background: var(--color-danger-soft); color: var(--color-danger); }.detail-failure { display: flex; align-items: center; justify-content: center; flex-direction: column; padding: 20px; }.detail-failure :deep(.el-empty) { padding: 0; }
.priority-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--space-3); width: 100%; }.priority-option { display: flex; align-items: flex-start; gap: 10px; min-height: 76px; padding: 12px; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); color: var(--color-text); text-align: left; cursor: pointer; }.priority-option:hover { border-color: var(--color-primary); }.priority-option.selected { border-color: var(--color-primary); background: var(--color-primary-soft); box-shadow: 0 0 0 1px var(--color-primary); }.priority-dot { width: 9px; height: 9px; flex: 0 0 9px; margin-top: 5px; border-radius: 50%; background: var(--color-info); }.priority-danger .priority-dot { background: var(--color-danger); }.priority-warning .priority-dot { background: var(--color-warning); }.priority-option strong { display: block; color: var(--color-text-strong); }.priority-option small { display: block; margin-top: 3px; color: var(--color-muted); font-size: 11px; line-height: 1.45; }
.field-help { display: flex; align-items: center; gap: 4px; margin-top: 6px; color: var(--color-muted); font-size: var(--text-xs); }.ticket-detail { padding-bottom: 24px; }.detail-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }.detail-heading h2 { margin-top: 4px; font-size: var(--text-xl); }.detail-tags { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 6px; }.detail-date { margin-top: 8px; color: var(--color-muted); font-size: var(--text-xs); }.detail-section { margin-top: 28px; }.detail-section h3 { margin-bottom: 10px; font-size: var(--text-md); }.plain-text { padding: 14px; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface-2); color: var(--color-text); line-height: 1.75; white-space: pre-wrap; overflow-wrap: anywhere; }.plain-text.note { border-left: 3px solid var(--color-primary); }.attachment-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }.attachment { display: block; overflow: hidden; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface-2); }.attachment img { display: block; width: 100%; height: 120px; object-fit: cover; }.attachment span { display: block; overflow: hidden; padding: 7px 9px; color: var(--color-muted); font-size: var(--text-xs); text-overflow: ellipsis; white-space: nowrap; }.attachment-placeholder { display: grid; place-items: center; width: 100%; height: 120px; border: 0; background: var(--color-surface-2); color: var(--color-muted); cursor: pointer; }.timeline-note { margin-top: 3px; color: var(--color-muted); white-space: pre-wrap; }
@media (max-width: 720px) { .ticket-row { align-items: flex-start; flex-direction: column; gap: 10px; }.ticket-row-meta { justify-content: flex-start; flex-wrap: wrap; }.priority-grid { grid-template-columns: 1fr; }.detail-heading { flex-direction: column; }.detail-tags { justify-content: flex-start; } }
</style>
