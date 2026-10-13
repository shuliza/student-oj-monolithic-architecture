<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, onMounted, ref, watch, type CSSProperties } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElNotification } from 'element-plus'
import { ArrowLeft, ArrowRight, Document, Operation, RefreshRight, Upload, VideoPlay } from '@element-plus/icons-vue'
const SqlMonacoEditor = defineAsyncComponent(() => import('@/components/SqlMonacoEditor.vue'))
import StatusTag from '@/components/ui/StatusTag.vue'
import ThemeToggle from '@/components/ui/ThemeToggle.vue'
import { problemApi, submissionApi } from '@/api'
import { useThemeStore } from '@/stores/theme'
import type { Problem, Submission } from '@/types'
import { renderMarkdown } from '@/utils/markdown'
import { getLastSqlProblemId, rememberLastSqlProblem } from '@/utils/lastProblem'

type SchemaTable = {
  name: string
  columns: { name: string; type: string }[]
}

type RunResult = {
  status: string
  runtimeMs: number
  message: string
  match: boolean
  columns: string[]
  rows: Record<string, unknown>[]
}

const route = useRoute()
const router = useRouter()
const theme = useThemeStore()
const problem = ref<Problem | null>(null)
const DEFAULT_SQL = 'SELECT s.name, c.course, c.score\nFROM student s\nJOIN score c ON s.id = c.student_id\nWHERE c.score >= 80;'
// 题目 3 已改造成固定的“第二高工资”查询；平台只接收一条 SQL，
// 没有运行时函数参数入口，因此不再把不可传入的 n 暴露给学生。
const NTH_HIGHEST_SALARY_SQL = 'SELECT (\n  SELECT DISTINCT Salary\n  FROM Employee\n  ORDER BY Salary DESC\n  LIMIT 1 OFFSET 1\n) AS second_highest_salary;'
const defaultSqlForProblem = (problemId: number) => problemId === 3 ? NTH_HIGHEST_SALARY_SQL : DEFAULT_SQL
const DRAFT_PREFIX = 'sql-draft:'
const sql = ref(DEFAULT_SQL)
// 标记“正在程序化加载题目”，期间 sql 变化不触发草稿自动保存，避免切题瞬间用默认值覆盖草稿。
let restoringDraft = false

function draftKey(problemId: number) {
  return `${DRAFT_PREFIX}${problemId}`
}
function loadDraft(problemId: number): string | null {
  try {
    return localStorage.getItem(draftKey(problemId))
  } catch {
    return null
  }
}
function saveDraft(problemId: number, value: string) {
  try {
    localStorage.setItem(draftKey(problemId), value)
  } catch {
    // localStorage 不可用时静默降级，不影响编辑。
  }
}
function clearDraft(problemId: number) {
  try {
    localStorage.removeItem(draftKey(problemId))
  } catch {
    // 忽略
  }
}
function loadDraftForProblem(problemId: number): string | null {
  const draft = loadDraft(problemId)
  // The old version of problem 3 asked students to create the LeetCode
  // getNthHighestSalary(n) function. That SQL cannot run through this OJ's
  // single-SELECT sandbox. Remove only that recognisable legacy draft so an
  // existing browser gets the new fixed-n template; keep every normal draft.
  if (problemId === 3 && draft && /getNthHighestSalary\s*\(|\bCREATE\s+FUNCTION\b/i.test(draft)) {
    clearDraft(problemId)
    return null
  }
  return draft
}
const result = ref<Submission | null>(null)
const selectedCaseOrdinal = ref(1)
const loadingSubmissionId = ref<number | null>(null)
const judging = ref(false)
const running = ref(false)
const loadingProblem = ref(false)
const editorReady = ref(false)
const activeProblemTab = ref('description')
const activeBottomTab = ref('cases')
const runResult = ref<RunResult | null>(null)
const mySubmissions = ref<Submission[]>([])
const editorRef = ref<{ layout: () => void } | null>(null)
const splitPercent = ref(29)
const bottomPanelHeight = ref(310)
const problemBankVisible = ref(false)
const problemBankKeyword = ref('')
const problemBankDifficulty = ref('')
const problemBankStatus = ref('')
const problemBankItems = ref<Problem[]>([])
const problemBankTotal = ref(0)
const problemBankOffset = ref(0)
const problemBankHasPrevious = ref(false)
const problemBankHasNext = ref(false)
const problemBankLoading = ref(false)
const problemBankLoadingPrevious = ref(false)
const problemBankListRef = ref<HTMLElement | null>(null)
const navigationItems = ref<Problem[]>([])
const navigationTotal = ref(0)
const navigationOffset = ref(0)
let problemBankSearchTimer: number | undefined
let draggingSplit = false
let draggingVerticalSplit = false
let verticalDragPointerId: number | null = null
let verticalDragStartY = 0
let verticalDragStartHeight = 0
let verticalDragPaneHeight = 0

const problemList = computed(() => navigationItems.value)
const currentProblemIndex = computed(() => problemList.value.findIndex((item) => item.id === problem.value?.id))
const previousProblem = computed(() => {
  const index = currentProblemIndex.value
  return index > 0 ? problemList.value[index - 1] : null
})
const nextProblem = computed(() => {
  const index = currentProblemIndex.value
  return index >= 0 && index < problemList.value.length - 1 ? problemList.value[index + 1] : null
})
const problemProgress = computed(() => {
  const index = currentProblemIndex.value
  return index >= 0 ? `${navigationOffset.value + index + 1} / ${navigationTotal.value}` : ''
})
const shortTitle = (title: string, maxLength = 14) =>
  title.length > maxLength ? `${title.slice(0, maxLength)}…` : title
const schemaTables = computed(() => parseSchema(problem.value?.sampleInput ?? ''))
const publicCaseInput = computed(() => normalizeCaseText(problem.value?.sampleInput ?? ''))
const publicCaseOutput = computed(() => normalizeCaseText(problem.value?.sampleOutput ?? ''))
const hasPublicCase = computed(() => Boolean(publicCaseInput.value || publicCaseOutput.value))
const descriptionHtml = computed(() => renderMarkdown(problem.value?.description))
const problemHint = computed(() => problem.value?.id === 3
  ? '本题已固定为“第二高的不同工资”（n = 2）。平台只执行一条 SQL，不接收运行时函数参数，请使用 LIMIT 1 OFFSET 1 取得第二高工资。'
  : '')
const workspaceStyle = computed<CSSProperties>(() => ({
  '--problem-width': `${splitPercent.value}%`,
  '--bottom-panel-height': `${bottomPanelHeight.value}px`
} as CSSProperties))

watch(
  [splitPercent, bottomPanelHeight],
  async () => {
    await nextTick()
    editorRef.value?.layout()
  },
  { flush: 'post' }
)
const requestBusy = computed(() => judging.value || running.value || loadingSubmissionId.value !== null || loadingProblem.value || !editorReady.value)
const initialLoading = computed(() => loadingProblem.value || !editorReady.value)
// A successful submission never offers hidden-dataset inspection, even if an
// older server happens to include those fields in its response.
const failedCaseResults = computed(() => result.value && !['ACCEPTED', 'PENDING'].includes(result.value.status)
  ? result.value.caseResults ?? []
  : [])
const selectedCase = computed(() => failedCaseResults.value.find((item) => item.ordinal === selectedCaseOrdinal.value)
  ?? failedCaseResults.value[0])
watch(result, (submission) => {
  selectedCaseOrdinal.value = submission?.caseResults?.find((item) => !item.match)?.ordinal
    ?? submission?.caseResults?.[0]?.ordinal ?? 1
})
const formatResultCell = (value: unknown) => {
  if (value === null || value === undefined) return 'NULL'
  if (value === '') return '\"\"'
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}
const statusTone = computed(() => {
  const status = result.value?.status ?? runResult.value?.status
  if (!status) return 'idle'
  if (status === 'ACCEPTED') return 'accepted'
  if (status === 'PENDING') return 'pending'
  if (status === 'TESTCASE_CONFIGURATION_ERROR') return 'configuration-error'
  return 'failed'
})

const submit = async () => {
  if (!problem.value || requestBusy.value) return
  if (!sql.value.trim()) {
    ElMessage.warning('请先编写 SQL')
    return
  }
  judging.value = true
  result.value = null
  runResult.value = null
  activeBottomTab.value = 'result'
  try {
    result.value = await problemApi.submit(problem.value.id, sql.value)
    if (result.value.status === 'PENDING') {
      ElNotification.info({ title: '判题中', message: '提交已进入队列，正在等待结果。' })
      result.value = await pollSubmission(result.value.id)
    }
    await loadMySubmissions()
    problem.value = await problemApi.detail(problem.value.id)
    const navigationIndex = navigationItems.value.findIndex((item) => item.id === problem.value?.id)
    if (navigationIndex >= 0) navigationItems.value[navigationIndex] = problem.value
    const bankIndex = problemBankItems.value.findIndex((item) => item.id === problem.value?.id)
    if (bankIndex >= 0) problemBankItems.value[bankIndex] = problem.value
    if (result.value.status === 'ACCEPTED') ElMessage.success('提交通过')
    else if (result.value.status === 'TESTCASE_CONFIGURATION_ERROR') ElMessage.warning('测试集配置需要教师修正，本次未完成判题')
    else ElMessage.warning('提交未通过，请查看各测试集的结果')
  } catch (error) {
    const message = isTimeoutError(error)
      ? '提交超时，请稍后在提交记录中查看结果。'
      : error instanceof Error ? error.message : '提交失败，请稍后重试'
    ElMessage.error(message)
  } finally {
    judging.value = false
  }
}

const pollSubmission = async (submissionId: number) => {
  const terminalStatuses = [
    'ACCEPTED', 'WRONG_ANSWER', 'TIME_LIMIT', 'TIME_LIMIT_EXCEEDED',
    'RESULT_LIMIT_EXCEEDED', 'SYSTEM_BUSY', 'TESTCASE_CONFIGURATION_ERROR', 'RUNTIME_ERROR', 'WA', 'TLE', 'RE'
  ]
  for (let index = 0; index < 20; index += 1) {
    const latest = await submissionApi.get(submissionId)
    if (terminalStatuses.includes(latest.status)) {
      return latest
    }
    await new Promise((resolve) => window.setTimeout(resolve, 1500))
  }
  throw new Error('判题超时，请稍后在提交记录中查看结果')
}

const formatSql = () => {
  const formatted = formatSqlText(sql.value)
  if (!formatted) {
    ElMessage.warning('请先编写 SQL')
    return
  }
  if (formatted === sql.value) {
    ElMessage.info('SQL 已是规范格式')
    return
  }
  sql.value = formatted
  ElMessage.success('已格式化 SQL')
}

const runOnly = async () => {
  if (!problem.value || requestBusy.value) return
  if (!sql.value.trim()) {
    ElMessage.warning('请先编写 SQL')
    return
  }
  running.value = true
  result.value = null
  runResult.value = null
  activeBottomTab.value = 'result'
  try {
    runResult.value = await problemApi.run(problem.value.id, sql.value)
    if (runResult.value.match) {
      ElMessage.success('试运行通过，结果与参考答案一致')
    } else if (runResult.value.status === 'ACCEPTED' || runResult.value.status === 'WRONG_ANSWER') {
      ElMessage.warning('试运行完成，结果与参考答案不一致')
    } else {
      ElMessage.error(runResult.value.message || '试运行未通过')
    }
  } catch (error) {
    ElMessage.error(isTimeoutError(error) ? '试运行超时，请检查 SQL 后重试。' : '试运行失败，请稍后重试')
  } finally {
    running.value = false
  }
}

function isTimeoutError(error: unknown) {
  if (!error || typeof error !== 'object') return false
  const candidate = error as { code?: unknown; message?: unknown }
  return candidate.code === 'ECONNABORTED'
    || candidate.code === 'ETIMEDOUT'
    || (typeof candidate.message === 'string' && /timeout|timed out/i.test(candidate.message))
}

const resetSql = () => {
  sql.value = defaultSqlForProblem(problem.value?.id ?? 0)
  runResult.value = null
  if (problem.value) {
    clearDraft(problem.value.id)
  }
  ElMessage.info('已重置为初始 SQL')
}

const loadMySubmissions = async () => {
  if (!problem.value) return
  mySubmissions.value = await submissionApi.mine(problem.value.id)
}

const viewSubmission = async (submission: Submission) => {
  if (requestBusy.value || !problem.value) return
  const problemId = problem.value.id
  loadingSubmissionId.value = submission.id
  try {
    const detail = await submissionApi.get(submission.id)
    if (problem.value?.id !== problemId) return
    result.value = detail
    runResult.value = null
    activeBottomTab.value = 'result'
  } catch {
    ElMessage.error('加载提交详情失败，请重试')
  } finally {
    loadingSubmissionId.value = null
  }
}

const goBack = () => {
  router.push('/student/problems')
}

const switchProblem = async (target: Problem | null) => {
  if (!target || requestBusy.value) return
  await loadProblem(target.id)
  await router.replace(`/student/editor/${target.id}`)
  const index = navigationItems.value.findIndex((item) => item.id === target.id)
  if (index <= 3 || index >= navigationItems.value.length - 4) {
    await loadNavigationWindow(target.id)
  }
}

const loadNavigationWindow = async (centerId: number) => {
  const result = await problemApi.window({ centerId, limit: 41 })
  navigationItems.value = result.items
  navigationTotal.value = result.total
  navigationOffset.value = result.offset
}

const loadProblemBankWindow = async (offset?: number, prepend = false) => {
  if (problemBankLoading.value || problemBankLoadingPrevious.value) return
  if (prepend) problemBankLoadingPrevious.value = true
  else problemBankLoading.value = true
  try {
    const wasEmpty = problemBankItems.value.length === 0
    const hadPrevious = problemBankHasPrevious.value
    const hadNext = problemBankHasNext.value
    const result = await problemApi.window({
      centerId: offset === undefined ? problem.value?.id : undefined,
      offset,
      limit: offset === undefined ? 41 : 40,
      keyword: problemBankKeyword.value.trim() || undefined,
      difficulty: problemBankDifficulty.value || undefined,
      status: problemBankStatus.value || undefined
    })
    const merged = new Map(problemBankItems.value.map((item) => [item.id, item]))
    result.items.forEach((item) => merged.set(item.id, item))
    problemBankItems.value = Array.from(merged.values()).sort((a, b) => a.id - b.id)
    problemBankTotal.value = result.total
    if (wasEmpty) {
      // 初次打开或搜索重置时，服务端窗口就是唯一可信的边界状态。
      problemBankOffset.value = result.offset
      problemBankHasPrevious.value = result.hasPrevious
      problemBankHasNext.value = result.hasNext
    } else if (prepend) {
      problemBankOffset.value = Math.min(problemBankOffset.value, result.offset)
      problemBankHasPrevious.value = result.hasPrevious
      problemBankHasNext.value = hadNext
    } else {
      problemBankHasPrevious.value = hadPrevious || result.hasPrevious
      problemBankHasNext.value = result.hasNext
    }
  } finally {
    problemBankLoading.value = false
    problemBankLoadingPrevious.value = false
  }
}

const resetProblemBankWindow = async (centerCurrent = true) => {
  problemBankItems.value = []
  problemBankOffset.value = 0
  problemBankTotal.value = 0
  await loadProblemBankWindow(centerCurrent ? undefined : 0)
  if (!centerCurrent) {
    await nextTick()
    if (problemBankListRef.value) problemBankListRef.value.scrollTop = 0
  }
}

const openProblemBank = async () => {
  problemBankVisible.value = true
  if (!problemBankItems.value.length) await resetProblemBankWindow(true)
  await nextTick()
  problemBankListRef.value
    ?.querySelector<HTMLElement>(`[data-problem-id="${problem.value?.id}"]`)
    ?.scrollIntoView({ block: 'center' })
}

const selectProblem = async (target: Problem) => {
  await switchProblem(target)
}

const onProblemBankScroll = async (event: Event) => {
  const element = event.currentTarget as HTMLElement
  if (element.scrollTop < 80 && problemBankHasPrevious.value && !problemBankLoadingPrevious.value) {
    const oldHeight = element.scrollHeight
    await loadProblemBankWindow(Math.max(0, problemBankOffset.value - 40), true)
    requestAnimationFrame(() => {
      element.scrollTop += element.scrollHeight - oldHeight
    })
    return
  }
  if (element.scrollHeight - element.scrollTop - element.clientHeight < 80 && problemBankHasNext.value) {
    await loadProblemBankWindow(problemBankOffset.value + problemBankItems.value.length)
  }
}

const refreshProblemBankSearch = () => {
  window.clearTimeout(problemBankSearchTimer)
  problemBankSearchTimer = window.setTimeout(() => void resetProblemBankWindow(false), 250)
}

const resetProblemState = () => {
  result.value = null
  runResult.value = null
  mySubmissions.value = []
  activeProblemTab.value = 'description'
  activeBottomTab.value = 'cases'
}

const loadProblem = async (id: number) => {
  // 切题前先把当前题目的编辑内容存为草稿，避免离开后丢失。
  if (problem.value && !restoringDraft) {
    saveDraft(problem.value.id, sql.value)
  }
  loadingProblem.value = true
  restoringDraft = true
  resetProblemState()
  // 恢复目标题目的草稿；没有草稿则用默认模板。
  sql.value = loadDraftForProblem(id) ?? defaultSqlForProblem(id)
  try {
    const [detail, submissions] = await Promise.all([
      problemApi.detail(id),
      submissionApi.mine(id)
    ])
    problem.value = detail
    rememberLastSqlProblem(problem.value.id)
    const navigationIndex = navigationItems.value.findIndex((item) => item.id === id)
    if (navigationIndex >= 0) navigationItems.value[navigationIndex] = problem.value
    const bankIndex = problemBankItems.value.findIndex((item) => item.id === id)
    if (bankIndex >= 0) problemBankItems.value[bankIndex] = problem.value
    mySubmissions.value = submissions
  } finally {
    loadingProblem.value = false
    restoringDraft = false
  }
}

function parseSchema(input: string): SchemaTable[] {
  const tables: SchemaTable[] = []
  let current: SchemaTable | null = null
  for (const rawLine of input.split(/\r?\n/)) {
    const tableMatch = rawLine.match(/^\s*-\s*`([^`]+)`\s*$/)
    if (tableMatch) {
      current = { name: tableMatch[1], columns: [] }
      tables.push(current)
      continue
    }
    const columnMatch = rawLine.match(/^\s{2,}-\s*`([^`]+)`\s*:\s*(.+?)\s*$/)
    if (columnMatch && current) {
      current.columns.push({ name: columnMatch[1], type: columnMatch[2] })
    }
  }
  if (tables.length) return tables

  // Keep compatibility with the compact schema format used by older problems.
  const matches = input.matchAll(/([\w一-龥]+)\(([^)]*)\)/g)
  return Array.from(matches, (match) => ({
    name: match[1],
    columns: match[2]
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean)
      .map((name) => ({ name, type: '' }))
  }))
}

const SQL_KEYWORDS = [
  'SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT', 'OFFSET',
  'LEFT JOIN', 'RIGHT JOIN', 'INNER JOIN', 'FULL JOIN', 'CROSS JOIN', 'JOIN',
  'ON', 'AND', 'OR', 'UNION ALL', 'UNION', 'INSERT INTO', 'VALUES', 'UPDATE',
  'SET', 'DELETE', 'AS', 'IN', 'NOT', 'LIKE', 'BETWEEN', 'IS NULL', 'IS NOT NULL',
  'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MAX', 'MIN', 'CASE', 'WHEN', 'THEN', 'ELSE',
  'END', 'OVER', 'PARTITION BY', 'WITH', 'DESC', 'ASC'
]
// 子句关键字：另起一行（JOIN 单独用组合正则处理，避免 LEFT JOIN 被二次拆分）。
const NEWLINE_KEYWORDS = ['FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT',
  'UNION ALL', 'UNION']

function formatSqlText(raw: string): string {
  if (!raw || !raw.trim()) return ''
  // 1. 提取并占位字符串字面量，避免内部内容被改写。
  const literals: string[] = []
  let work = raw.replace(/'(?:[^'\\]|\\.|'')*'/g, (m) => {
    literals.push(m)
    return `@@LIT${literals.length - 1}@@`
  })
  // 2. 压缩空白。
  work = work.replace(/\s+/g, ' ').trim().replace(/\s*([,();])\s*/g, '$1 ').trim()
  // 3. 关键字统一大写（按长度降序，先匹配多词关键字）。
  ;[...SQL_KEYWORDS].sort((a, b) => b.length - a.length).forEach((kw) => {
    const pattern = new RegExp(`\\b${kw.replace(/ /g, '\\s+')}\\b`, 'gi')
    work = work.replace(pattern, kw)
  })
  // 4. 子句关键字前换行。
  NEWLINE_KEYWORDS.sort((a, b) => b.length - a.length).forEach((kw) => {
    const pattern = new RegExp(`\\s*\\b${kw.replace(/ /g, '\\s+')}\\b`, 'g')
    work = work.replace(pattern, `\n${kw}`)
  })
  // 4b. JOIN（含 LEFT/RIGHT/INNER/FULL/CROSS [OUTER]）整体前换行。
  work = work.replace(/\s*\b((?:LEFT|RIGHT|INNER|FULL|CROSS)(?:\s+OUTER)?\s+)?JOIN\b/g,
    (_, prefix) => `\n${(prefix || '').trim()}${prefix ? ' ' : ''}JOIN`)
  // 5. SELECT 字段、AND/OR 缩进换行。
  work = work.replace(/\bSELECT\b\s*/g, 'SELECT\n  ')
  work = work.replace(/\s*,\s*/g, ',\n  ')
  work = work.replace(/\s*\b(AND|OR)\b\s*/g, '\n  $1 ')
  // 6. 行内整理（保留行首缩进）+ 结尾分号。
  let result = work
    .split('\n')
    .map((line) => {
      const indent = line.match(/^\s*/)?.[0] ?? ''
      const body = line.slice(indent.length).replace(/\s+/g, ' ').replace(/\s*;\s*$/, '').trimEnd()
      return indent + body
    })
    .filter((line, idx, arr) => line.trim() !== '' || idx === arr.length - 1)
    .join('\n')
    .trim()
  if (!result.endsWith(';')) result += ';'
  // 7. 还原字符串字面量。
  result = result.replace(/@@LIT(\d+)@@/g, (_, i) => literals[Number(i)])
  return result
}

function normalizeCaseText(value: string) {
  const trimmed = value.replace(/\r\n/g, '\n').replace(/\r/g, '\n').trim()
  return trimmed === '请参考题目描述' ? '' : trimmed
}

function startSplitDrag(event: PointerEvent) {
  if (draggingVerticalSplit) return
  event.preventDefault()
  draggingSplit = true
  document.body.classList.add('is-resizing-split')
  window.addEventListener('pointermove', onSplitDrag)
  window.addEventListener('pointerup', stopSplitDrag, { once: true })
}

function onSplitDrag(event: PointerEvent) {
  if (!draggingSplit) return
  const workspace = document.querySelector<HTMLElement>('.workspace')
  if (!workspace) return
  const rect = workspace.getBoundingClientRect()
  const next = ((event.clientX - rect.left) / rect.width) * 100
  splitPercent.value = Math.min(60, Math.max(24, next))
}

function stopSplitDrag() {
  draggingSplit = false
  document.body.classList.remove('is-resizing-split')
  window.removeEventListener('pointermove', onSplitDrag)
}

function startVerticalSplitDrag(event: PointerEvent) {
  if (draggingSplit || draggingVerticalSplit) return
  event.preventDefault()
  event.stopPropagation()
  beginVerticalSplitDrag(event.clientY, event.pointerId, event.currentTarget as HTMLElement)
}

function startVerticalMouseSplitDrag(event: MouseEvent) {
  // Pointer-capable browsers dispatch mousedown after pointerdown. In that
  // case the drag is already active and this fallback is a no-op. It remains
  // useful for embedded/older browsers where pointer events are incomplete.
  if (draggingSplit || draggingVerticalSplit) return
  event.preventDefault()
  event.stopPropagation()
  beginVerticalSplitDrag(event.clientY, null, event.currentTarget as HTMLElement)
}

/**
 * Start a vertical resize from either a PointerEvent or the mouse fallback.
 * Some embedded browsers expose PointerEvent but do not deliver pointermove
 * after the pointer leaves a small grid divider, so the listeners are attached
 * to the document in capture phase and a plain mouse path is kept as a
 * fallback. The visible grip is deliberately smaller than this hit target.
 */
function beginVerticalSplitDrag(startY: number, pointerId: number | null, target: HTMLElement | null) {
  if (draggingSplit || draggingVerticalSplit) return
  const codingPane = document.querySelector<HTMLElement>('.coding-pane')
  if (!codingPane) return
  // Keep the capture as a best-effort optimisation. The document listeners
  // below are the reliable path when the pointer leaves the divider.
  try {
    if (pointerId !== null) target?.setPointerCapture?.(pointerId)
  } catch {
    // Some embedded browsers reject capture for a synthetic mouse pointer.
  }
  verticalDragPointerId = pointerId
  verticalDragStartY = startY
  verticalDragStartHeight = bottomPanelHeight.value
  verticalDragPaneHeight = codingPane.getBoundingClientRect().height
  draggingVerticalSplit = true
  document.body.classList.add('is-resizing-vertical-split')
  document.addEventListener('pointermove', onVerticalSplitDrag, true)
  document.addEventListener('pointerup', stopVerticalSplitDrag, true)
  document.addEventListener('pointercancel', stopVerticalSplitDrag, true)
  document.addEventListener('mousemove', onMouseVerticalSplitDrag, true)
  document.addEventListener('mouseup', stopVerticalSplitDrag, true)
}

function onVerticalSplitDrag(event: PointerEvent) {
  if (!draggingVerticalSplit || (verticalDragPointerId !== null && event.pointerId !== verticalDragPointerId)) return
  updateVerticalSplitHeight(event.clientY)
}

function onMouseVerticalSplitDrag(event: MouseEvent) {
  if (!draggingVerticalSplit || verticalDragPointerId !== null) return
  updateVerticalSplitHeight(event.clientY)
}

function updateVerticalSplitHeight(clientY: number) {
  const dividerSize = 18
  const gridGap = 4
  const minCodeHeight = 220
  const minBottomHeight = 170
  const maxBottomHeight = Math.max(minBottomHeight, verticalDragPaneHeight - dividerSize - minCodeHeight - gridGap * 2)
  const next = verticalDragStartHeight + (verticalDragStartY - clientY)
  bottomPanelHeight.value = Math.min(maxBottomHeight, Math.max(minBottomHeight, next))
}

function stopVerticalSplitDrag() {
  draggingVerticalSplit = false
  verticalDragPointerId = null
  document.body.classList.remove('is-resizing-vertical-split')
  document.removeEventListener('pointermove', onVerticalSplitDrag, true)
  document.removeEventListener('pointerup', stopVerticalSplitDrag, true)
  document.removeEventListener('pointercancel', stopVerticalSplitDrag, true)
  document.removeEventListener('mousemove', onMouseVerticalSplitDrag, true)
  document.removeEventListener('mouseup', stopVerticalSplitDrag, true)
}

function adjustVerticalSplitByKeyboard(event: KeyboardEvent) {
  if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return
  event.preventDefault()
  const codingPane = document.querySelector<HTMLElement>('.coding-pane')
  if (!codingPane) return
  const dividerSize = 18
  const gridGap = 4
  const minCodeHeight = 220
  const minBottomHeight = 170
  const maxBottomHeight = Math.max(minBottomHeight, codingPane.getBoundingClientRect().height - dividerSize - minCodeHeight - gridGap * 2)
  const delta = event.key === 'ArrowUp' ? 24 : -24
  bottomPanelHeight.value = Math.min(maxBottomHeight, Math.max(minBottomHeight, bottomPanelHeight.value + delta))
}

onMounted(async () => {
  const routeProblemId = Number(route.params.id)
  const initialProblemId = Number.isInteger(routeProblemId) && routeProblemId > 0
    ? routeProblemId
    : (getLastSqlProblemId() ?? 101)
  await Promise.all([
    loadProblem(initialProblemId),
    loadNavigationWindow(initialProblemId)
  ])
  if (!route.params.id) {
    await router.replace(`/student/editor/${initialProblemId}`)
  }
})

watch(
  () => route.params.id,
  async (id) => {
    const nextId = Number(id ?? 101)
    if (!Number.isNaN(nextId) && nextId !== problem.value?.id) {
      await loadProblem(nextId)
      if (!navigationItems.value.some((item) => item.id === nextId)) {
        await loadNavigationWindow(nextId)
      }
    }
  }
)

watch([problemBankKeyword, problemBankDifficulty, problemBankStatus], refreshProblemBankSearch)

onBeforeUnmount(() => {
  window.clearTimeout(problemBankSearchTimer)
  window.removeEventListener('pointermove', onSplitDrag)
  stopVerticalSplitDrag()
})

// 编辑内容变化时自动保存为当前题目的草稿（加载/恢复阶段除外）。
watch(sql, (value) => {
  if (!restoringDraft && problem.value) {
    saveDraft(problem.value.id, value)
  }
})
</script>

<template>
  <div v-if="problem" class="leetcode-sql" :class="{ 'theme-light': !theme.isDark }">
    <header class="topbar">
      <div class="topbar-left">
        <el-button class="icon-button" :icon="ArrowLeft" circle text @click="goBack" />
        <span class="brand-mark">SQL OJ</span>
        <span class="nav-item active">数据库</span>
        <button class="nav-item nav-link" type="button" @click="openProblemBank">题库</button>
      </div>
      <div class="topbar-actions">
        <div class="problem-switcher">
          <el-button
            class="switch-button"
            :icon="ArrowLeft"
            :disabled="!previousProblem || loadingProblem"
            :loading="loadingProblem"
            @click="switchProblem(previousProblem)"
          >
            <span class="switch-title" :title="previousProblem?.title || '上一题'">{{ previousProblem ? shortTitle(previousProblem.title) : '上一题' }}</span>
          </el-button>
          <span v-if="problemProgress" class="problem-progress">{{ problemProgress }}</span>
          <el-button
            class="switch-button"
            :icon="ArrowRight"
            :disabled="!nextProblem || loadingProblem"
            @click="switchProblem(nextProblem)"
          >
            <span class="switch-title" :title="nextProblem?.title || '下一题'">{{ nextProblem ? shortTitle(nextProblem.title) : '下一题' }}</span>
          </el-button>
        </div>
        <el-button class="ghost-action" :icon="RefreshRight" text :disabled="requestBusy" @click="resetSql">重置</el-button>
        <ThemeToggle />
        <el-button class="run-button" :icon="VideoPlay" :loading="running" :disabled="requestBusy" @click="runOnly">运行</el-button>
        <el-button class="submit-button" :icon="Upload" :loading="judging" :disabled="requestBusy" @click="submit">提交</el-button>
      </div>
    </header>

    <main class="workspace" :style="workspaceStyle">
      <section class="problem-pane">
        <div class="pane-tabs">
          <button :class="{ active: activeProblemTab === 'description' }" @click="activeProblemTab = 'description'">
            <el-icon><Document /></el-icon>
            题目描述
          </button>
          <button :class="{ active: activeProblemTab === 'submissions' }" @click="activeProblemTab = 'submissions'">提交记录</button>
        </div>

        <div class="problem-scroll">
          <template v-if="activeProblemTab === 'description'">
            <h1>{{ problem.id }}. {{ problem.title }}</h1>
            <div class="meta-row">
              <span class="difficulty" :class="problem.difficulty.toLowerCase()">
                {{ problem.difficulty === 'EASY' ? '简单' : problem.difficulty === 'MEDIUM' ? '中等' : '困难' }}
              </span>
              <span v-for="tag in problem.tags" :key="tag" class="tag">{{ tag }}</span>
              <span class="pass-rate">通过率 {{ problem.passRate }}%</span>
            </div>

            <div class="description problem-html" v-html="descriptionHtml"></div>
            <div v-if="problemHint" class="problem-hint">{{ problemHint }}</div>

            <section class="schema-section">
              <h2>可用表结构</h2>
              <div v-for="table in schemaTables" :key="table.name" class="schema-table">
                <div class="schema-name">表：{{ table.name }}</div>
                <table>
                  <thead>
                    <tr>
                      <th>列名</th>
                      <th>类型</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="column in table.columns" :key="column.name">
                      <td>{{ column.name }}</td>
                      <td>{{ column.type || '未标注' }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>

            <section class="example-section">
              <h2>结果格式</h2>
              <pre>{{ problem.sampleOutput }}</pre>
            </section>
          </template>

          <div v-else class="tab-list">
            <template v-if="mySubmissions.length">
              <div v-for="item in mySubmissions" :key="item.id" class="submission-item">
                <StatusTag :status="item.status" />
                <span class="submission-score">{{ item.score }} 分</span>
                <span class="submission-runtime">{{ item.runtimeMs }}ms</span>
                <span class="submission-time">{{ item.submittedAt }}</span>
                <el-button size="small" text :loading="loadingSubmissionId === item.id" :disabled="requestBusy" @click="viewSubmission(item)">查看结果</el-button>
              </div>
            </template>
            <div v-else class="empty-state">
              <el-icon><Operation /></el-icon>
              <span>本题暂无提交记录，正式提交后会同步更新。</span>
            </div>
          </div>
        </div>
      </section>

      <div class="workspace-divider" role="separator" aria-label="调整题目和代码区域宽度" @pointerdown="startSplitDrag">
        <span></span>
      </div>

      <section class="coding-pane">
        <div class="code-panel">
          <div class="panel-titlebar">
            <div class="title-left">
              <span class="status-dot"></span>
              <strong>代码</strong>
            </div>
            <div class="title-tools">
              <el-button size="small" text :disabled="requestBusy" @click="formatSql">格式化</el-button>
            </div>
          </div>
          <SqlMonacoEditor ref="editorRef" v-model="sql" height="100%" @ready="editorReady = true" />
        </div>

        <div
          class="vertical-workspace-divider"
          role="separator"
          aria-label="调整代码和结果区域高度"
          aria-valuemin="170"
          aria-valuemax="800"
          :aria-valuenow="Math.round(bottomPanelHeight)"
          aria-orientation="horizontal"
          @pointerdown="startVerticalSplitDrag"
          @mousedown="startVerticalMouseSplitDrag"
          @keydown="adjustVerticalSplitByKeyboard"
          tabindex="0"
        >
          <span></span>
        </div>

        <div class="bottom-panel">
          <div class="pane-tabs compact">
            <button :class="{ active: activeBottomTab === 'cases' }" @click="activeBottomTab = 'cases'">测试用例</button>
            <button :class="{ active: activeBottomTab === 'result' }" @click="activeBottomTab = 'result'">测试结果</button>
          </div>

          <div v-if="activeBottomTab === 'cases'" class="case-body">
            <div class="case-pill">基础测试集</div>
            <p class="case-help">运行仅使用基础测试集；提交会同时验证基础测试集和两个边界测试集。</p>
            <template v-if="hasPublicCase">
              <div v-if="publicCaseInput" class="case-block">
                <div class="case-title">输入</div>
                <pre>{{ publicCaseInput }}</pre>
              </div>
              <div v-if="publicCaseOutput" class="case-block">
                <div class="case-title">预期输出</div>
                <pre>{{ publicCaseOutput }}</pre>
              </div>
            </template>
            <template v-else>
              <div v-for="table in schemaTables" :key="table.name" class="case-block">
                <div class="case-title">{{ table.name }} =</div>
                <pre>| {{ table.columns.map((column) => column.name).join(' | ') }} |
| {{ table.columns.map(() => '--------').join(' | ') }} |</pre>
              </div>
            </template>
          </div>

          <div v-else class="result-body" :class="statusTone">
            <el-empty v-if="!result && !runResult" description="暂无运行结果" />
            <template v-else-if="runResult && !result">
              <div class="result-head">
                <StatusTag :status="runResult.status" />
                <strong>{{ runResult.match ? 100 : 0 }} 分</strong>
                <span>{{ runResult.runtimeMs }}ms</span>
              </div>
              <p v-if="runResult.message" class="result-message">{{ runResult.message }}</p>
              <el-table
                v-if="runResult.columns.length"
                :data="runResult.rows"
                size="small"
                border
                class="run-result-table"
              >
                <el-table-column
                  v-for="column in runResult.columns"
                  :key="column"
                  :prop="column"
                  :label="column"
                  min-width="120"
                  show-overflow-tooltip
                />
              </el-table>
            </template>
            <template v-else-if="result">
              <div class="result-head">
                <StatusTag :status="result.status" />
                <strong>{{ result.score }} 分</strong>
                <span>{{ result.runtimeMs }}ms</span>
              </div>
              <p v-if="result.status === 'ACCEPTED'" class="submission-success" role="status">提交通过，结果正确。</p>
              <p v-else-if="result.message" class="result-message">{{ result.message }}</p>
              <template v-if="failedCaseResults.length">
                <div class="dataset-tabs" role="tablist" aria-label="提交测试集结果">
                  <button
                    v-for="item in failedCaseResults"
                    :id="`dataset-tab-${item.ordinal}`"
                    :key="item.ordinal"
                    class="dataset-tab"
                    :class="{ active: selectedCase?.ordinal === item.ordinal, passed: item.match, failed: !item.match }"
                    role="tab"
                    :aria-selected="selectedCase?.ordinal === item.ordinal"
                    :aria-controls="`dataset-panel-${item.ordinal}`"
                    @click="selectedCaseOrdinal = item.ordinal"
                  >
                    <span>{{ item.ordinal === 1 ? '基础测试集' : `边界测试集 ${item.ordinal - 1}` }}</span>
                    <small>{{ item.match ? '通过' : '未通过' }}</small>
                  </button>
                </div>
                <section
                  v-if="selectedCase"
                  :id="`dataset-panel-${selectedCase.ordinal}`"
                  class="dataset-panel"
                  role="tabpanel"
                  :aria-labelledby="`dataset-tab-${selectedCase.ordinal}`"
                >
                  <div class="dataset-summary">
                    <StatusTag :status="selectedCase.status" />
                    <span>{{ selectedCase.runtimeMs }}ms</span>
                    <span v-if="selectedCase.label">{{ selectedCase.label }}</span>
                  </div>
                  <p v-if="selectedCase.message" class="dataset-message" :class="{ error: !selectedCase.match }">{{ selectedCase.message }}</p>
                  <div class="dataset-comparison">
                    <section v-for="side in ['expected', 'actual'] as const" :key="side" class="output-card">
                      <h3>{{ side === 'expected' ? '预期输出' : '实际输出' }} <small>{{ (side === 'expected' ? selectedCase.expectedRows : selectedCase.rows).length }} 行</small></h3>
                      <div class="output-table-scroll">
                        <table v-if="(side === 'expected' ? selectedCase.expectedColumns : selectedCase.columns).length" class="output-table">
                          <thead><tr><th v-for="(column, index) in (side === 'expected' ? selectedCase.expectedColumns : selectedCase.columns)" :key="index" scope="col">{{ column }}</th></tr></thead>
                          <tbody>
                            <tr v-for="(row, rowIndex) in (side === 'expected' ? selectedCase.expectedRows : selectedCase.rows)" :key="rowIndex">
                              <td v-for="(column, columnIndex) in (side === 'expected' ? selectedCase.expectedColumns : selectedCase.columns)" :key="columnIndex" :class="{ 'null-value': row[column] === null || row[column] === undefined }">{{ formatResultCell(row[column]) }}</td>
                            </tr>
                          </tbody>
                        </table>
                        <p v-if="!(side === 'expected' ? selectedCase.expectedRows : selectedCase.rows).length" class="output-empty">
                          {{ side === 'actual' && !['ACCEPTED', 'WRONG_ANSWER', 'WA'].includes(selectedCase.status) ? '执行未完成，没有可显示的输出。请查看上方错误信息。' : '空结果集（0 行）' }}
                        </p>
                      </div>
                    </section>
                  </div>
                  <p class="case-help">NULL 表示空值，"" 表示空字符串。列名、列数和结果行均可在两侧对比。</p>
                </section>
              </template>
            </template>
          </div>
        </div>
      </section>
    </main>

    <div v-if="initialLoading" class="workspace-loading-mask" role="status" aria-live="polite">
      <div class="workspace-loading-card">
        <span class="workspace-loading-spinner" aria-hidden="true"></span>
        <strong>正在加载练习环境</strong>
        <span>题目和编辑器准备完成后即可操作</span>
      </div>
    </div>

    <el-dialog
      v-model="problemBankVisible"
      class="problem-bank-dialog"
      title="题库"
      width="min(900px, calc(100vw - 32px))"
      top="4vh"
      append-to-body
    >
      <div class="problem-bank-toolbar">
        <el-input v-model="problemBankKeyword" clearable placeholder="搜索题号或题目名称" />
        <el-select v-model="problemBankDifficulty" clearable placeholder="难度">
          <el-option label="简单" value="EASY" />
          <el-option label="中等" value="MEDIUM" />
          <el-option label="困难" value="HARD" />
        </el-select>
        <el-select v-model="problemBankStatus" clearable placeholder="状态">
          <el-option label="待攻略" value="TODO" />
          <el-option label="错误未解决" value="FAILED" />
          <el-option label="已攻略" value="ACCEPTED" />
        </el-select>
      </div>
      <div class="problem-bank-summary">
        共 {{ problemBankTotal }} 道题目，已加载 {{ problemBankItems.length }} 道；滚动到顶部或底部继续加载
      </div>
      <div ref="problemBankListRef" class="problem-bank-list" @scroll.passive="onProblemBankScroll">
        <div v-if="problemBankLoadingPrevious" class="problem-bank-loading">正在加载上一批 40 道题目…</div>
        <button
          v-for="item in problemBankItems"
          :key="item.id"
          type="button"
          :data-problem-id="item.id"
          class="problem-bank-row"
          :class="{ current: item.id === problem.id }"
          @click="selectProblem(item)"
        >
          <span class="problem-bank-id">{{ item.id }}</span>
          <span class="problem-bank-title" :title="item.title">{{ item.title }}</span>
          <span class="problem-bank-difficulty" :class="item.difficulty.toLowerCase()">
            {{ item.difficulty === 'EASY' ? '简单' : item.difficulty === 'MEDIUM' ? '中等' : '困难' }}
          </span>
          <StatusTag :status="item.status" />
        </button>
        <div v-if="problemBankLoading && problemBankItems.length" class="problem-bank-loading">正在加载下一批题目…</div>
        <div v-if="problemBankLoading && !problemBankItems.length" class="problem-bank-empty">正在加载题库…</div>
        <div v-else-if="!problemBankItems.length" class="problem-bank-empty">没有符合条件的题目</div>
      </div>
    </el-dialog>
  </div>
  <div v-else class="workspace-loading-screen" role="status" aria-live="polite">
    <div class="workspace-loading-card">
      <span class="workspace-loading-spinner" aria-hidden="true"></span>
      <strong>正在加载练习环境</strong>
      <span>正在准备题目和编辑器</span>
    </div>
  </div>
</template>

<style scoped>
.leetcode-sql {
  --workspace-bg: #0b1120;
  --workspace-surface: #111827;
  --workspace-surface-2: #162033;
  --workspace-surface-3: #1f2937;
  --workspace-border: #29364d;
  --workspace-text: #f8fafc;
  --workspace-muted: #94a3b8;
  --workspace-accent: #22c55e;
  height: 100vh;
  color: var(--workspace-text);
  background:
    radial-gradient(circle at 80% 0, rgba(34, 197, 94, 0.1), transparent 320px),
    var(--workspace-bg);
  overflow: hidden;
}

.workspace-loading-mask,
.workspace-loading-screen {
  position: fixed;
  inset: 0;
  z-index: 30;
  display: grid;
  place-items: center;
  background: color-mix(in srgb, var(--workspace-bg, #0b1120) 88%, transparent);
  color: var(--workspace-text, #f8fafc);
}
.workspace-loading-mask { position: absolute; }
.workspace-loading-card { display: grid; justify-items: center; gap: 8px; min-width: 230px; padding: 24px 28px; border: 1px solid var(--workspace-border, #29364d); border-radius: 12px; background: var(--workspace-surface, #111827); box-shadow: 0 18px 48px rgba(0, 0, 0, .2); }
.workspace-loading-card strong { font-size: 15px; }
.workspace-loading-card > span:last-child { color: var(--workspace-muted, #94a3b8); font-size: 12px; }
.workspace-loading-spinner { width: 24px; height: 24px; border: 3px solid color-mix(in srgb, var(--workspace-muted, #94a3b8) 35%, transparent); border-top-color: var(--workspace-accent, #22c55e); border-radius: 50%; animation: workspace-spin .8s linear infinite; }
@keyframes workspace-spin { to { transform: rotate(360deg); } }

.leetcode-sql.theme-light {
  --workspace-bg: #f4f6fb;
  --workspace-surface: #ffffff;
  --workspace-surface-2: #eef2f7;
  --workspace-surface-3: #e3e8f0;
  --workspace-border: #d5dce7;
  --workspace-text: #182235;
  --workspace-muted: #64748b;
  --workspace-accent: #16a34a;
  background: var(--workspace-bg);
}

.leetcode-sql.theme-light .topbar {
  background: rgba(255, 255, 255, 0.96);
}

.leetcode-sql.theme-light .brand-mark,
.leetcode-sql.theme-light .nav-item.active {
  color: var(--workspace-text);
}

.leetcode-sql.theme-light .switch-button,
.leetcode-sql.theme-light .run-button {
  color: #334155;
  background: #e8edf4;
}

.leetcode-sql.theme-light .submit-button {
  color: #ffffff;
}

.leetcode-sql.theme-light pre {
  color: #243044;
  background: #f1f5f9;
}

.leetcode-sql.theme-light .description-table {
  color: #243044;
  background: #f8fafc;
}

.leetcode-sql.theme-light .description,
.leetcode-sql.theme-light .schema-section h2,
.leetcode-sql.theme-light .example-section h2 {
  color: var(--workspace-text);
}

.leetcode-sql.theme-light .difficulty,
.leetcode-sql.theme-light .tag,
.leetcode-sql.theme-light .pass-rate {
  color: #334155;
  background: #e8edf4;
}

.leetcode-sql.theme-light .problem-html :deep(code) {
  color: #1e293b;
  background: #e8edf4;
}

.leetcode-sql.theme-light .schema-name,
.leetcode-sql.theme-light .case-title {
  color: #475569;
}

.leetcode-sql.theme-light .schema-table table {
  color: #182235;
  background: #ffffff;
}

.leetcode-sql.theme-light .schema-table th {
  color: #334155;
  background: #e8edf4;
}

.leetcode-sql.theme-light .schema-table td {
  color: #182235;
  background: #ffffff;
}

.topbar {
  height: 46px;
  padding: 0 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--workspace-border);
  background: rgba(15, 23, 42, 0.94);
  backdrop-filter: blur(14px);
}

.topbar-left,
.topbar-actions,
.title-left,
.title-tools,
.meta-row,
.result-head {
  display: flex;
  align-items: center;
}

.topbar-left {
  gap: 10px;
}

.topbar-actions {
  gap: 8px;
}

.problem-switcher {
  height: 32px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding-right: 8px;
  margin-right: 2px;
  border-right: 1px solid var(--workspace-border);
}

.switch-button {
  height: 28px;
  min-width: 112px;
  max-width: 190px;
  border: 1px solid var(--workspace-border);
  border-radius: 6px;
  color: #dbeafe;
  background: #172033;
  font-weight: 600;
}

.switch-title {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.problem-progress {
  min-width: 48px;
  color: var(--workspace-muted);
  font-size: 12px;
  text-align: center;
}

.icon-button {
  color: var(--workspace-muted);
}

.brand-mark {
  color: #ffffff;
  font-weight: 780;
}

.nav-item {
  padding: 0;
  border: 0;
  color: var(--workspace-muted);
  font-size: 13px;
}

.nav-link {
  cursor: pointer;
  background: transparent;
}

.nav-link:hover {
  color: var(--workspace-text);
}

.nav-item.active {
  color: #ffffff;
  font-weight: 600;
}

.ghost-action {
  color: var(--workspace-muted);
}

.run-button,
.submit-button {
  height: 28px;
  border: 0;
  border-radius: 6px;
  font-weight: 600;
}

.run-button {
  color: #dbeafe;
  background: #1e293b;
}

.submit-button {
  color: #052e16;
  background: var(--workspace-accent);
}

.workspace {
  height: calc(100vh - 46px);
  min-height: 0;
  padding: 10px;
  display: grid;
  grid-template-columns: minmax(280px, var(--problem-width, 29%)) 10px minmax(0, 1fr);
  gap: 0;
}

.workspace-divider {
  position: relative;
  display: grid;
  place-items: center;
  cursor: col-resize;
  touch-action: none;
}

.workspace-divider span {
  width: 3px;
  height: 54px;
  border-radius: 3px;
  background: var(--workspace-border);
  transition: background .15s ease, height .15s ease;
}

.workspace-divider:hover span,
body.is-resizing-split .workspace-divider span {
  height: 84px;
  background: var(--workspace-accent);
}

.problem-pane,
.code-panel,
.bottom-panel {
  min-width: 0;
  border-radius: 8px;
  border: 1px solid var(--workspace-border);
  background: var(--workspace-surface);
  overflow: hidden;
}

.problem-pane {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.pane-tabs {
  height: 40px;
  padding: 0 12px;
  display: flex;
  align-items: center;
  gap: 8px;
  border-bottom: 1px solid var(--workspace-border);
  background: var(--workspace-surface-2);
}

.pane-tabs button {
  height: 28px;
  padding: 0 10px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 0;
  border-radius: 6px;
  color: var(--workspace-muted);
  background: transparent;
  cursor: pointer;
}

.pane-tabs button.active {
  color: var(--workspace-text);
  background: var(--workspace-surface-3);
}

.pane-tabs.compact {
  height: 38px;
}

.problem-scroll {
  padding: 22px 18px 28px;
  flex: 1;
  overflow: auto;
}

.problem-scroll h1 {
  margin: 0 0 14px;
  color: var(--workspace-text);
  font-size: 24px;
  line-height: 1.3;
}

.meta-row {
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 22px;
}

.difficulty,
.tag,
.pass-rate {
  height: 24px;
  padding: 0 9px;
  display: inline-flex;
  align-items: center;
  border-radius: 12px;
  color: #dbeafe;
  background: #1e293b;
  font-size: 12px;
}

.difficulty.easy {
  color: #22c55e;
  background: rgba(34, 197, 94, 0.14);
}

.difficulty.medium {
  color: #f59e0b;
  background: rgba(245, 158, 11, 0.14);
}

.difficulty.hard {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.14);
}

.description {
  color: #e5edf7;
  font-size: 15px;
  line-height: 1.8;
}

.problem-hint {
  margin: 14px 0 18px;
  padding: 10px 12px;
  border-left: 3px solid var(--workspace-accent);
  border-radius: 4px;
  color: var(--workspace-muted);
  background: color-mix(in srgb, var(--workspace-accent) 10%, transparent);
  font-size: 13px;
  line-height: 1.6;
}

.description-blocks {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.description-blocks p {
  margin: 0;
}

.description-table {
  margin: 2px 0 4px;
  padding: 12px;
  border: 1px solid #26364f;
  border-radius: 6px;
  color: #dbeafe;
  background: #0b1220;
  white-space: pre;
  font-size: 12px;
  line-height: 1.55;
}

.problem-html :deep(p) {
  margin: 0 0 14px;
}

.problem-html :deep(pre) {
  margin: 12px 0 18px;
  white-space: pre;
}

.problem-html :deep(code) {
  padding: 2px 5px;
  border-radius: 4px;
  color: #f9fafb;
  background: #243047;
}

.problem-html :deep(table) {
  width: 100%;
  max-width: 100%;
  margin: 18px 0 22px;
  border-collapse: collapse;
  table-layout: auto;
  font-size: 13px;
  line-height: 1.55;
}

.problem-html :deep(thead) {
  background: var(--workspace-surface-2);
}

.problem-html :deep(th),
.problem-html :deep(td) {
  min-width: 88px;
  padding: 9px 12px;
  border: 1px solid var(--workspace-border);
  color: var(--workspace-text);
  text-align: left;
  vertical-align: top;
  white-space: normal;
  overflow-wrap: anywhere;
  word-break: break-word;
}

.problem-html :deep(th) {
  color: var(--workspace-text);
  font-weight: 700;
}

.problem-html :deep(tr:nth-child(even)) {
  background: color-mix(in srgb, var(--workspace-surface-2) 45%, transparent);
}

.schema-section,
.example-section {
  margin-top: 26px;
}

.schema-section h2,
.example-section h2 {
  margin: 0 0 12px;
  color: #ffffff;
  font-size: 16px;
}

.schema-table {
  margin-bottom: 18px;
}

.schema-name,
.case-title {
  margin-bottom: 8px;
  color: var(--workspace-muted);
  font-size: 13px;
}

table {
  width: 100%;
  border-collapse: collapse;
  color: var(--workspace-text);
  font-size: 13px;
}

th,
td {
  padding: 9px 10px;
  border: 1px solid var(--workspace-border);
  text-align: left;
}

th {
  color: var(--workspace-text);
  background: var(--workspace-surface-2);
}

pre {
  margin: 0;
  padding: 14px;
  border-radius: 6px;
  color: #f4f4f5;
  background: #0f172a;
  overflow: auto;
  font-family: Consolas, "Courier New", monospace;
  font-size: 13px;
  line-height: 1.7;
}

.empty-state {
  min-height: 220px;
  display: grid;
  place-items: center;
  gap: 10px;
  color: var(--workspace-muted);
  text-align: center;
}

.empty-state .el-icon {
  font-size: 28px;
}

.tab-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.ai-history-item {
  padding: 12px 14px;
  border: 1px solid var(--workspace-border);
  border-radius: 8px;
  background: #0f172a;
}

.ai-history-time {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--workspace-muted);
  margin-bottom: 6px;
}

.ai-history-text {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
  color: #e6e6e6;
  white-space: pre-wrap;
}

.submission-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 14px;
  border: 1px solid var(--workspace-border);
  border-radius: 8px;
  background: #0f172a;
  font-size: 13px;
  color: #cfcfcf;
}

.submission-time {
  margin-left: auto;
  color: var(--workspace-muted);
}

.coding-pane {
  min-width: 0;
  min-height: 0;
  height: 100%;
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-rows: minmax(220px, 1fr) 18px var(--bottom-panel-height, 310px);
  gap: 4px;
}

.vertical-workspace-divider {
  position: relative;
  display: grid;
  place-items: center;
  z-index: 2;
  min-height: 18px;
  outline: none;
  user-select: none;
  cursor: row-resize;
  touch-action: none;
}

/* The visible grip is intentionally small, but the actual hit target is
   wider so a drag can start even when the pointer lands a few pixels above
   or below the line. */
.vertical-workspace-divider::before {
  content: '';
  position: absolute;
  inset: -3px -4px;
  z-index: 0;
  cursor: row-resize;
}

.vertical-workspace-divider:focus-visible {
  border-radius: 5px;
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--workspace-accent) 55%, transparent);
}

.vertical-workspace-divider span {
  position: relative;
  z-index: 1;
  width: 54px;
  height: 3px;
  pointer-events: none;
  border-radius: 3px;
  background: var(--workspace-border);
  transition: background .15s ease, width .15s ease;
}

.vertical-workspace-divider:hover span,
body.is-resizing-vertical-split .vertical-workspace-divider span {
  width: 84px;
  background: var(--workspace-accent);
}

.code-panel {
  min-height: 0;
  display: grid;
  grid-template-rows: 42px minmax(0, 1fr);
}

.panel-titlebar {
  padding: 0 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--workspace-border);
  background: var(--workspace-surface-2);
}

.title-left,
.title-tools {
  gap: 10px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--workspace-accent);
  box-shadow: 0 0 0 4px rgba(34, 197, 94, 0.12);
}

.bottom-panel {
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.case-body,
.result-body {
  padding: 14px 18px;
  flex: 1;
  overflow: auto;
}

.case-pill {
  width: fit-content;
  margin-bottom: 14px;
  padding: 7px 16px;
  border-radius: 8px;
  color: #ffffff;
  background: #263449;
  font-weight: 700;
  font-size: 13px;
}

.case-block {
  margin-bottom: 18px;
}

.result-body {
  border-top: 2px solid transparent;
}

.result-body.accepted {
  border-color: #22c55e;
}

.result-body.failed {
  border-color: #ef4444;
}

.result-body.pending {
  border-color: #409eff;
}

.result-body.configuration-error { border-color: #d97706; }

.result-head {
  gap: 14px;
  margin-bottom: 12px;
}

.result-message {
  margin: 0 0 14px;
  color: var(--workspace-text);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.run-result-table {
  --el-table-bg-color: var(--workspace-surface);
  --el-table-tr-bg-color: var(--workspace-surface);
  --el-table-header-bg-color: var(--workspace-surface-2);
  --el-table-text-color: var(--workspace-text);
  --el-table-header-text-color: var(--workspace-text);
  --el-table-border-color: var(--workspace-border);
  --el-table-row-hover-bg-color: var(--workspace-surface-3);
}

.case-help {
  margin: 8px 0 14px;
  color: var(--workspace-muted);
  font-size: 12px;
  line-height: 1.6;
}

.submission-success {
  color: var(--workspace-accent);
  font-weight: 600;
}

.dataset-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}

.dataset-tab {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border: 1px solid var(--workspace-border);
  border-radius: 7px;
  color: var(--workspace-text);
  background: var(--workspace-surface-2);
  cursor: pointer;
}

.dataset-tab.active {
  border-color: var(--workspace-text);
  background: var(--workspace-surface-3);
  box-shadow: inset 0 -2px var(--workspace-text);
}

.dataset-tab:focus-visible {
  outline: 2px solid var(--workspace-accent);
  outline-offset: 2px;
}

.dataset-tab.passed small { color: var(--workspace-accent); }
.dataset-tab.failed small { color: #f87171; }
.theme-light .dataset-tab.failed small { color: #b91c1c; }

.dataset-summary {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  color: var(--workspace-muted);
  font-size: 12px;
}

.dataset-message {
  padding: 10px 12px;
  border-radius: 6px;
  color: var(--workspace-text);
  background: var(--workspace-surface-2);
  font-size: 13px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.dataset-message.error { border-left: 3px solid #ef4444; }

.dataset-comparison {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
  gap: 12px;
  margin-top: 12px;
}

.output-card {
  min-width: 0;
  border: 1px solid var(--workspace-border);
  border-radius: 7px;
  overflow: hidden;
  background: var(--workspace-surface);
}

.output-card h3 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin: 0;
  padding: 10px 12px;
  border-bottom: 1px solid var(--workspace-border);
  color: var(--workspace-text);
  background: var(--workspace-surface-2);
  font-size: 13px;
}

.output-card h3 small { color: var(--workspace-muted); font-weight: 400; }
.output-table-scroll { max-height: 340px; overflow: auto; }
.output-table { width: 100%; border-collapse: collapse; color: var(--workspace-text); font-size: 12px; }
.output-table th,
.output-table td {
  padding: 8px 10px;
  border: 1px solid var(--workspace-border);
  text-align: left;
  vertical-align: top;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  min-width: 75px;
  max-width: 320px;
}
.output-table th { background: var(--workspace-surface-2); font-weight: 600; }
.output-table .null-value { color: var(--workspace-muted); font-style: italic; }
.output-empty { margin: 0; padding: 14px 12px; color: var(--workspace-muted); font-size: 12px; line-height: 1.6; }

:deep(.problem-bank-dialog) {
  color: var(--color-text);
}

:deep(.problem-bank-dialog .el-dialog__body) {
  padding-top: 8px;
}

.problem-bank-toolbar {
  display: grid;
  grid-template-columns: minmax(220px, 1fr) 140px 150px;
  gap: 10px;
  margin-bottom: 10px;
}

.problem-bank-summary {
  margin-bottom: 10px;
  color: var(--color-muted);
  font-size: 12px;
}

.problem-bank-list {
  max-height: min(58vh, 600px);
  overflow: auto;
  border: 1px solid var(--color-border);
  border-radius: 8px;
}

.problem-bank-row {
  width: 100%;
  min-height: 50px;
  display: grid;
  grid-template-columns: 58px minmax(0, 1fr) 70px 112px;
  align-items: center;
  gap: 12px;
  padding: 9px 12px;
  border: 0;
  border-bottom: 1px solid var(--color-border);
  color: var(--color-text);
  background: var(--color-surface);
  text-align: left;
  cursor: pointer;
}

.problem-bank-row:last-child {
  border-bottom: 0;
}

.problem-bank-row:hover,
.problem-bank-row.current {
  background: var(--color-primary-soft);
}

.problem-bank-id {
  color: var(--color-muted);
  font-family: var(--font-mono);
  font-size: 13px;
}

.problem-bank-title {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.problem-bank-difficulty {
  font-size: 12px;
  font-weight: 650;
}

.problem-bank-difficulty.easy { color: var(--color-success); }
.problem-bank-difficulty.medium { color: var(--color-warning); }
.problem-bank-difficulty.hard { color: var(--color-danger); }

.problem-bank-empty {
  padding: 36px 16px;
  color: var(--color-muted);
  text-align: center;
}

.problem-bank-loading {
  padding: 10px 12px;
  color: var(--color-muted);
  background: var(--color-surface-2);
  font-size: 12px;
  text-align: center;
}

:deep(.monaco-host) {
  height: 100%;
  border: 0;
  border-radius: 0;
}

@media (max-width: 920px) {
  .leetcode-sql {
    height: auto;
    min-height: 100vh;
    overflow: auto;
  }

  .topbar {
    height: auto;
    min-height: 46px;
    flex-wrap: wrap;
    gap: 8px;
    padding: 8px 10px;
  }

  .topbar-left,
  .topbar-actions {
    flex-wrap: wrap;
  }

  .workspace {
    height: auto;
    grid-template-columns: 1fr;
  }

  .workspace-divider {
    display: none;
  }

  .problem-pane {
    min-height: 520px;
  }

  .coding-pane {
    /* The vertical splitter is hidden below this breakpoint, so the result
       panel must occupy the second grid track instead of inheriting the
       splitter's 10px track. */
    grid-template-rows: 560px 320px;
  }

  .vertical-workspace-divider {
    display: none;
  }

  .problem-bank-toolbar {
    grid-template-columns: 1fr;
  }

  .problem-bank-row {
    grid-template-columns: 44px minmax(0, 1fr) 58px;
  }

  :deep(.problem-bank-row .status-tag) {
    grid-column: 2 / -1;
    grid-row: 2;
    justify-self: start;
  }
}
</style>
