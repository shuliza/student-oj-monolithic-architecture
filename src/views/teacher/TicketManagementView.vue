<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Check, EditPen, Refresh, Search } from '@element-plus/icons-vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { ticketApi } from '@/api'
import type { Ticket, TicketPriority, TicketStatus } from '@/types'

type TagType = 'success' | 'warning' | 'danger' | 'info'
const priorities: Array<{ value: TicketPriority; label: string; type: TagType }> = [
  { value: 'SEVERE', label: '严重', type: 'danger' },
  { value: 'MODERATE', label: '中度', type: 'warning' },
  { value: 'SUGGESTION', label: '建议', type: 'info' }
]
const statuses: Array<{ value: TicketStatus; label: string; type: TagType }> = [
  { value: 'UNREVIEWED', label: '未审核', type: 'info' },
  { value: 'PLANNED', label: '计划解决', type: 'warning' },
  { value: 'IN_PROGRESS', label: '解决中', type: 'warning' },
  { value: 'REJECTED', label: '已驳回', type: 'danger' },
  { value: 'RESOLVED', label: '已解决', type: 'success' }
]
const statusLabel = (value?: TicketStatus) => statuses.find((item) => item.value === value)?.label ?? value ?? '—'
const statusType = (value?: TicketStatus) => statuses.find((item) => item.value === value)?.type ?? 'info'
const priorityLabel = (value?: TicketPriority) => priorities.find((item) => item.value === value)?.label ?? value ?? '—'
const priorityType = (value?: TicketPriority) => priorities.find((item) => item.value === value)?.type ?? 'info'
const formatDate = (value?: string) => value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '—'

const rows = ref<Ticket[]>([])
const total = ref(0)
const page = ref(1)
const size = 15
const keyword = ref('')
const filterStatus = ref<TicketStatus | ''>('')
const filterPriority = ref<TicketPriority | ''>('')
const loading = ref(false)
const loadError = ref(false)
const drawerVisible = ref(false)
const detailLoading = ref(false)
const detailError = ref(false)
const selectedTicket = ref<Ticket | null>(null)
const activeTicket = ref<Ticket | null>(null)
const saving = ref(false)
const editVisible = ref(false)
const editSaving = ref(false)
const editForm = ref({ title: '', content: '', severity: 'SUGGESTION' as TicketPriority })
const nextStatus = ref<TicketStatus | ''>('')
const resolutionNote = ref('')
const attachmentSources = ref<Record<string, string>>({})
const attachmentErrors = ref<Record<string, boolean>>({})
const clearAttachmentSources = () => {
  Object.values(attachmentSources.value).forEach((source) => URL.revokeObjectURL(source))
  attachmentSources.value = {}
}

const totalLabel = computed(() => `${total.value} 条工单`)
const allowedTransitions = (status?: TicketStatus) => {
  if (status === 'UNREVIEWED') return statuses.filter((item) => ['PLANNED', 'IN_PROGRESS', 'REJECTED', 'RESOLVED'].includes(item.value))
  if (status === 'PLANNED') return statuses.filter((item) => ['IN_PROGRESS', 'REJECTED', 'RESOLVED'].includes(item.value))
  if (status === 'IN_PROGRESS') return statuses.filter((item) => ['PLANNED', 'REJECTED', 'RESOLVED'].includes(item.value))
  return []
}
const fetchTickets = async () => {
  loading.value = true
  loadError.value = false
  try {
    const result = await ticketApi.teacherList({ keyword: keyword.value.trim() || undefined, status: filterStatus.value || undefined, severity: filterPriority.value || undefined, page: page.value, size })
    rows.value = result.items
    total.value = result.total
  } catch { loadError.value = true } finally { loading.value = false }
}
const runSearch = () => { page.value = 1; fetchTickets() }
const openDetail = async (row: Ticket) => {
  drawerVisible.value = true
  detailLoading.value = true
  detailError.value = false
  selectedTicket.value = row
  activeTicket.value = null
  clearAttachmentSources()
  nextStatus.value = ''
  resolutionNote.value = row.handlingDescription ?? ''
  attachmentErrors.value = {}
  try {
    const detail = await ticketApi.teacherDetail(row.id)
    if (!detail) throw new Error('工单详情为空')
    activeTicket.value = detail
    await Promise.all((detail.attachments ?? []).map(loadAttachment))
  } catch { detailError.value = true } finally { detailLoading.value = false }
}
const openEdit = () => {
  if (!activeTicket.value) return
  editForm.value = {
    title: activeTicket.value.title,
    content: activeTicket.value.content,
    severity: activeTicket.value.severity
  }
  editVisible.value = true
}
const saveTicketEdits = async () => {
  if (!activeTicket.value) return
  if (!editForm.value.title.trim()) return ElMessage.warning('请填写工单标题')
  if (!editForm.value.content.trim()) return ElMessage.warning('请填写工单描述')
  editSaving.value = true
  try {
    activeTicket.value = await ticketApi.updateTicket(activeTicket.value.id, {
      title: editForm.value.title.trim(),
      content: editForm.value.content,
      severity: editForm.value.severity
    })
    editVisible.value = false
    ElMessage.success('工单信息已更新，学生原始描述已保留')
    await fetchTickets()
  } finally { editSaving.value = false }
}
const attachmentKey = (attachment: { id: number; downloadUrl: string }) => String(attachment.id)
const loadAttachment = async (attachment: { id: number; downloadUrl: string }) => {
  const key = attachmentKey(attachment)
  if (attachmentSources.value[key]) return
  try {
    const blob = await ticketApi.attachment(attachment.downloadUrl, true)
    attachmentSources.value = { ...attachmentSources.value, [key]: URL.createObjectURL(blob) }
  } catch { attachmentErrors.value = { ...attachmentErrors.value, [key]: true } }
}
const attachmentSource = (attachment: { id: number; downloadUrl: string }) => attachmentSources.value[attachmentKey(attachment)] ?? ''
const updateTicketStatus = async () => {
  if (!activeTicket.value || !nextStatus.value) return ElMessage.warning('请选择工单状态')
  if (!resolutionNote.value.trim() && nextStatus.value === 'REJECTED') return ElMessage.warning('驳回工单时请填写处理备注')
  saving.value = true
  try {
    activeTicket.value = await ticketApi.updateStatus(activeTicket.value.id, nextStatus.value, resolutionNote.value.trim() || undefined)
    ElMessage.success('工单状态已更新')
    nextStatus.value = ''
    await fetchTickets()
  } finally { saving.value = false }
}
const handlePageChange = (value: number) => { page.value = value; fetchTickets() }
onMounted(fetchTickets)
onUnmounted(clearAttachmentSources)
</script>

<template>
  <div class="page ticket-management-page">
    <PageHeader title="反馈工单" subtitle="审核学生反馈、跟进处理进度并留下清晰的处理记录。">
      <template #actions><el-button text :icon="Refresh" @click="fetchTickets">刷新</el-button></template>
    </PageHeader>
    <div class="toolbar filters">
      <el-input v-model="keyword" clearable :prefix-icon="Search" placeholder="标题 / 学生姓名 / 学号" style="width: 250px" @keyup.enter="runSearch" />
      <el-select v-model="filterStatus" clearable placeholder="全部状态" style="width: 145px" @change="runSearch"><el-option v-for="item in statuses" :key="item.value" :label="item.label" :value="item.value" /></el-select>
      <el-select v-model="filterPriority" clearable placeholder="全部优先级" style="width: 145px" @change="runSearch"><el-option v-for="item in priorities" :key="item.value" :label="item.label" :value="item.value" /></el-select>
      <el-button type="primary" :icon="Search" @click="runSearch">查询</el-button>
      <span class="total-label">{{ totalLabel }}</span>
    </div>
    <el-card class="section-card" v-loading="loading">
      <div v-if="loadError" class="load-error"><span>工单列表加载失败</span><el-button type="primary" text @click="fetchTickets">重试</el-button></div>
      <el-table v-else-if="rows.length" :data="rows" row-key="id" @row-click="openDetail">
        <el-table-column prop="id" label="编号" width="86"><template #default="{ row }"><span class="ticket-id">#{{ row.id }}</span></template></el-table-column>
        <el-table-column label="工单" min-width="320"><template #default="{ row }"><div class="title-cell"><strong>{{ row.title }}</strong><span>{{ row.content }}</span></div></template></el-table-column>
        <el-table-column label="学生" min-width="145"><template #default="{ row }"><div>{{ row.studentName ?? '—' }}</div><small class="muted">{{ row.studentUsername ?? '' }}</small></template></el-table-column>
        <el-table-column label="优先级" width="100"><template #default="{ row }"><el-tag size="small" :type="priorityType(row.severity)">{{ priorityLabel(row.severity) }}</el-tag></template></el-table-column>
        <el-table-column label="状态" width="115"><template #default="{ row }"><el-tag size="small" :type="statusType(row.status)">{{ statusLabel(row.status) }}</el-tag></template></el-table-column>
        <el-table-column label="提交时间" width="170"><template #default="{ row }"><span class="muted">{{ formatDate(row.createdAt) }}</span></template></el-table-column>
        <el-table-column label="操作" width="90" fixed="right"><template #default="{ row }"><el-button link type="primary" @click.stop="openDetail(row)">查看</el-button></template></el-table-column>
      </el-table>
      <EmptyState v-else-if="!loadError" description="没有符合条件的工单" min-height="280px" />
      <el-pagination v-if="total > size" class="ticket-pagination" layout="prev, pager, next" :current-page="page" :page-size="size" :total="total" @current-change="handlePageChange" />
    </el-card>

    <el-drawer v-model="drawerVisible" title="工单详情" size="min(760px, 100%)">
      <div v-if="detailError" class="detail-failure"><el-empty description="工单详情加载失败" /><el-button type="primary" :icon="Refresh" @click="selectedTicket && openDetail(selectedTicket)">重试</el-button></div>
      <div v-if="activeTicket" v-loading="detailLoading" class="management-detail">
        <div class="detail-heading"><div><span class="ticket-id">#{{ activeTicket.id }}</span><h2>{{ activeTicket.title }}</h2><p class="muted">{{ activeTicket.studentName ?? '学生' }} <span v-if="activeTicket.studentUsername">· {{ activeTicket.studentUsername }}</span></p></div><div class="detail-tags"><el-tag :type="priorityType(activeTicket.severity)">{{ priorityLabel(activeTicket.severity) }}</el-tag><el-tag :type="statusType(activeTicket.status)">{{ statusLabel(activeTicket.status) }}</el-tag></div></div>
        <div class="detail-date">提交于 {{ formatDate(activeTicket.createdAt) }}<span v-if="activeTicket.updatedAt"> · 更新于 {{ formatDate(activeTicket.updatedAt) }}</span></div>
        <div class="detail-actions"><el-button :icon="EditPen" @click="openEdit">编辑标题、描述和严重度</el-button></div>
        <section v-if="activeTicket.originalContent && activeTicket.originalContent !== activeTicket.content" class="detail-section"><h3>学生原始描述</h3><div class="plain-text">{{ activeTicket.originalContent }}</div></section>
        <section class="detail-section"><h3>{{ activeTicket.originalContent && activeTicket.originalContent !== activeTicket.content ? '当前工单描述' : '问题描述' }}</h3><div class="plain-text" :class="{ 'revised-content': activeTicket.originalContent && activeTicket.originalContent !== activeTicket.content }">{{ activeTicket.content }}</div></section>
        <section v-if="activeTicket.attachments?.length" class="detail-section"><h3>截图</h3><div class="attachment-grid"><div v-for="attachment in activeTicket.attachments" :key="attachmentKey(attachment)" class="attachment"><a v-if="attachmentSource(attachment)" :href="attachmentSource(attachment)" target="_blank" rel="noreferrer"><img :src="attachmentSource(attachment)" :alt="attachment.originalName" /></a><button v-else type="button" class="attachment-placeholder" @click="loadAttachment(attachment)">{{ attachmentErrors[attachmentKey(attachment)] ? '加载失败，点击重试' : '截图加载中' }}</button><span>{{ attachment.originalName }}</span></div></div></section>
        <section class="detail-section update-panel"><h3>更新处理状态</h3><div v-if="allowedTransitions(activeTicket.status).length" class="update-form"><el-select v-model="nextStatus" placeholder="选择下一状态"><el-option v-for="item in allowedTransitions(activeTicket.status)" :key="item.value" :label="item.label" :value="item.value" /></el-select><el-input v-model="resolutionNote" type="textarea" :rows="3" maxlength="1000" show-word-limit placeholder="处理备注（学生可见）" /><el-button type="primary" :icon="Check" :loading="saving" @click="updateTicketStatus">保存状态</el-button></div><el-alert v-else title="该工单已结束，当前没有可用的状态流转。" type="info" :closable="false" show-icon /></section>
        <section class="detail-section"><h3>状态时间线</h3><el-timeline v-if="activeTicket.history?.length"><el-timeline-item v-for="event in activeTicket.history" :key="event.id" :timestamp="formatDate(event.createdAt)" placement="top"><strong>{{ event.fromStatus ? `${statusLabel(event.fromStatus)} → ` : '' }}{{ statusLabel(event.toStatus) }}</strong><p v-if="event.note" class="timeline-note">{{ event.note }}</p><small v-if="event.changedByName">{{ event.changedByName }}</small></el-timeline-item></el-timeline><p v-else class="muted">暂无状态记录。</p></section>
      </div>
    </el-drawer>

    <el-dialog v-model="editVisible" title="编辑工单内容" width="640px" append-to-body>
      <el-form label-position="top">
        <el-form-item label="标题" required><el-input v-model="editForm.title" maxlength="200" show-word-limit /></el-form-item>
        <el-form-item label="严重度"><el-select v-model="editForm.severity" style="width: 100%"><el-option v-for="item in priorities" :key="item.value" :label="item.label" :value="item.value" /></el-select></el-form-item>
        <el-form-item label="当前工单描述" required><el-input v-model="editForm.content" type="textarea" :rows="7" maxlength="100000" show-word-limit resize="vertical" /></el-form-item>
        <div v-if="activeTicket?.originalContent && activeTicket.originalContent !== activeTicket.content" class="original-note"><strong>学生原始描述</strong><p>{{ activeTicket.originalContent }}</p></div>
      </el-form>
      <template #footer><el-button @click="editVisible = false">取消</el-button><el-button type="primary" :loading="editSaving" @click="saveTicketEdits">保存修改</el-button></template>
    </el-dialog>
  </div>
</template>

<style scoped>
.filters { justify-content: flex-start; }.total-label { margin-left: auto; color: var(--color-muted); font-size: var(--text-sm); }.title-cell { min-width: 0; }.title-cell strong, .title-cell span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }.title-cell span { margin-top: 3px; color: var(--color-muted); font-size: var(--text-xs); }.ticket-id { color: var(--color-primary); font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 700; }.ticket-pagination { justify-content: flex-end; margin-top: var(--space-5); }.management-detail { padding-bottom: 24px; }.detail-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }.detail-heading h2 { margin-top: 4px; font-size: var(--text-xl); }.detail-heading p { margin-top: 8px; font-size: var(--text-sm); }.detail-tags { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 6px; }.detail-date { margin-top: 8px; color: var(--color-muted); font-size: var(--text-xs); }.detail-actions { display: flex; justify-content: flex-end; margin-top: 16px; }.detail-section { margin-top: 28px; }.detail-section h3 { margin-bottom: 10px; font-size: var(--text-md); }.plain-text { padding: 14px; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface-2); line-height: 1.75; white-space: pre-wrap; overflow-wrap: anywhere; }.revised-content { border-left: 3px solid var(--color-primary); }.original-note { margin-top: -6px; padding: 12px; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface-2); }.original-note strong { color: var(--color-text-strong); font-size: var(--text-sm); }.original-note p { margin-top: 7px; color: var(--color-muted); white-space: pre-wrap; overflow-wrap: anywhere; }.attachment-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }.attachment { display: block; overflow: hidden; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface-2); }.attachment img { display: block; width: 100%; height: 120px; object-fit: cover; }.attachment span { display: block; overflow: hidden; padding: 7px 9px; color: var(--color-muted); font-size: var(--text-xs); text-overflow: ellipsis; white-space: nowrap; }.update-panel { padding: 16px; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface-2); }.update-form { display: flex; flex-direction: column; gap: 10px; }.update-form .el-select, .update-form .el-input { width: 100%; }.timeline-note { margin-top: 3px; color: var(--color-muted); white-space: pre-wrap; }.muted { color: var(--color-muted); }.load-error { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 12px; border-radius: var(--radius-md); background: var(--color-danger-soft); color: var(--color-danger); }.detail-failure { display: flex; align-items: center; justify-content: center; flex-direction: column; padding: 20px; }.detail-failure :deep(.el-empty) { padding: 0; }
@media (max-width: 720px) { .total-label { width: 100%; margin-left: 0; }.detail-heading { flex-direction: column; }.detail-tags { justify-content: flex-start; } }
.attachment-placeholder { display: grid; place-items: center; width: 100%; height: 120px; border: 0; background: var(--color-surface-2); color: var(--color-muted); cursor: pointer; }
</style>
