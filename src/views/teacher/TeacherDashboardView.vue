<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Calendar, Collection, DataLine, Search, TrendCharts, UserFilled } from '@element-plus/icons-vue'
import ActivityHeatmap from '@/components/ActivityHeatmap.vue'
import StatusTag from '@/components/ui/StatusTag.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import StatCard from '@/components/ui/StatCard.vue'
import ChartBox from '@/components/ui/ChartBox.vue'
import { problemApi, statisticsApi, submissionApi, teacherApi } from '@/api'
import { useProblemStore } from '@/stores/problem'
import { useStatisticsStore } from '@/stores/statistics'
import type { ClassGroup, StudentCompletion, User } from '@/types'
import { recentActivity } from '@/utils/activity'

const problemStore = useProblemStore()
const statisticsStore = useStatisticsStore()

const students = ref<User[]>([])
const groups = ref<ClassGroup[]>([])
const selectedGroup = ref('')
const selectedStudentId = ref<number | ''>('')
const completionList = ref<StudentCompletion[]>([])
const rejudgingId = ref<number | null>(null)
const completionLoading = ref(false)
const completionRange = ref<[string, string]>([todayDate(), todayDate()])
const difficultyCounts = ref<Record<string, number>>({})

const groupOptions = computed(() => {
  const names = new Set<string>()
  groups.value.forEach((item) => names.add(item.name))
  students.value.forEach((item) => {
    if (item.groupName) names.add(item.groupName)
  })
  return Array.from(names)
})

const studentsInGroup = computed(() =>
  students.value.filter((item) => !selectedGroup.value || item.groupName === selectedGroup.value)
)

const scopeName = computed(() => {
  if (!selectedGroup.value) return '全部班级'
  const selectedStudent = studentsInGroup.value.find((item) => item.id === selectedStudentId.value)
  return selectedStudent ? `${selectedGroup.value} / ${selectedStudent.realName}` : selectedGroup.value
})

// 题目难度分布（饼图）
const difficultyOption = computed(() => {
  const counter = { EASY: 0, MEDIUM: 0, HARD: 0 }
  difficultyCounts.value.EASY && (counter.EASY = difficultyCounts.value.EASY)
  difficultyCounts.value.MEDIUM && (counter.MEDIUM = difficultyCounts.value.MEDIUM)
  difficultyCounts.value.HARD && (counter.HARD = difficultyCounts.value.HARD)
  return {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0, textStyle: { color: 'var(--color-text)' } },
    series: [
      {
        type: 'pie',
        radius: ['52%', '74%'],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: 'var(--color-surface)', borderWidth: 2 },
        label: { show: false },
        data: [
          { value: counter.EASY, name: '简单', itemStyle: { color: '#16a34a' } },
          { value: counter.MEDIUM, name: '中等', itemStyle: { color: '#d97706' } },
          { value: counter.HARD, name: '困难', itemStyle: { color: '#dc2626' } }
        ]
      }
    ]
  }
})

// 近 14 天提交趋势（柱图）
const submissionTrendOption = computed(() => {
  const days = recentActivity(statisticsStore.activity, 14)
  return {
    grid: { left: 8, right: 12, top: 24, bottom: 24, containLabel: true },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: days.map((d) => d.date.slice(5)),
      axisLabel: { color: 'var(--color-text)' }
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: 'var(--color-border)' } },
      axisLabel: { color: 'var(--color-text)' }
    },
    series: [
      {
        type: 'bar',
        data: days.map((d) => d.count),
        barWidth: '52%',
        itemStyle: { color: 'var(--color-primary)', borderRadius: [4, 4, 0, 0] }
      }
    ]
  }
})

watch(selectedGroup, async () => {
  selectedStudentId.value = ''
  await loadScopedData()
})

watch(selectedStudentId, async () => {
  await loadScopedData()
})

onMounted(async () => {
  const [studentList, groupList] = await Promise.all([
    teacherApi.students(),
    teacherApi.groups(),
    loadScopedData()
  ])
  students.value = studentList
  groups.value = groupList
})

async function loadScopedData() {
  const params = selectedGroup.value
    ? {
        groupName: selectedGroup.value,
        studentId: selectedStudentId.value === '' ? undefined : selectedStudentId.value
      }
    : undefined

  await Promise.all([
    // The dashboard chart must use the current active problem set rather than
    // the store's initial empty cache (or a student's previously loaded list).
    problemStore.fetchProblems(),
    problemApi.difficultyCounts().then((rows) => {
      difficultyCounts.value = Object.fromEntries(rows.map((row) => [row.difficulty, row.problem_count]))
    }),
    statisticsStore.fetchOverview(params),
    statisticsStore.fetchActivity(params),
    problemStore.fetchSubmissions(params),
    loadCompletion()
  ])
}

async function loadCompletion() {
  const [startDate, endDate] = completionRange.value
  if (!startDate || !endDate) return
  completionLoading.value = true
  try {
    completionList.value = await statisticsApi.teacherCompletion({
      startDate,
      endDate,
      groupName: selectedGroup.value || undefined,
      studentId: selectedStudentId.value === '' ? undefined : selectedStudentId.value
    })
  } finally {
    completionLoading.value = false
  }
}

async function queryCompletion() {
  if (!completionRange.value[0] || !completionRange.value[1]) {
    ElMessage.warning('请选择完整的统计日期范围')
    return
  }
  if (completionRange.value[0] > completionRange.value[1]) {
    ElMessage.warning('开始日期不能晚于结束日期')
    return
  }
  await loadCompletion()
}

function todayDate() {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

async function rejudge(row: { id: number }) {
  rejudgingId.value = row.id
  try {
    const result = await submissionApi.rejudge(row.id)
    ElMessage.success(`重判完成：${result.status}`)
    await loadScopedData()
  } catch {
    // 错误信息由 http 拦截器统一提示
  } finally {
    rejudgingId.value = null
  }
}
</script>

<template>
  <div class="page">
    <PageHeader title="教学数据看板" subtitle="班级、题库、提交与通过率概览。">
      <template #actions>
        <el-select v-model="selectedGroup" placeholder="班级" clearable style="width: 170px">
          <el-option v-for="name in groupOptions" :key="name" :label="name" :value="name" />
        </el-select>
        <el-select
          v-model="selectedStudentId"
          placeholder="学生"
          clearable
          filterable
          :disabled="!selectedGroup"
          style="width: 170px"
        >
          <el-option
            v-for="student in studentsInGroup"
            :key="student.id"
            :label="`${student.realName} ${student.studentNo ?? ''}`"
            :value="student.id"
          />
        </el-select>
      </template>
    </PageHeader>

    <div class="scope-line">当前范围：{{ scopeName }}</div>

    <div class="metric-grid">
      <StatCard label="学生数量" :value="statisticsStore.overview.students" :icon="UserFilled" accent="primary" />
      <StatCard label="题目数量" :value="statisticsStore.overview.problems" :icon="Collection" accent="info" />
      <StatCard label="今日做题数量" :value="statisticsStore.overview.todaySubmissions" :icon="DataLine" accent="success" />
      <StatCard label="提交次数" :value="statisticsStore.overview.submissions.toLocaleString()" :icon="DataLine" accent="warning" />
      <StatCard label="平均通过率" :value="`${statisticsStore.overview.passRate}%`" :icon="TrendCharts" accent="danger" />
    </div>

    <div class="grid-2">
      <el-card class="section-card">
        <h2 class="card-title">近 14 天提交趋势</h2>
        <ChartBox :option="submissionTrendOption" height="260px" />
      </el-card>
      <el-card class="section-card">
        <h2 class="card-title">题目难度分布</h2>
        <ChartBox :option="difficultyOption" height="260px" />
      </el-card>
    </div>

    <div class="grid-2">
      <el-card class="section-card">
        <h2 class="card-title">{{ selectedStudentId === '' ? '班级活跃图' : '学生活跃图' }}</h2>
        <ActivityHeatmap :data="statisticsStore.activity" :months="3" />
      </el-card>
      <el-card class="section-card">
        <h2 class="card-title">最近提交</h2>
        <el-table :data="problemStore.submissions" height="280" empty-text="暂无提交记录">
          <el-table-column prop="userName" label="学生" width="100" />
          <el-table-column prop="problemTitle" label="题目" />
          <el-table-column label="结果" width="120"><template #default="{ row }"><StatusTag :status="row.status" /></template></el-table-column>
          <el-table-column prop="runtimeMs" label="耗时" width="80" />
          <el-table-column label="操作" width="90">
            <template #default="{ row }">
              <el-button type="primary" link size="small" :loading="rejudgingId === row.id" @click="rejudge(row)">重判</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>

    <el-card class="section-card completion-card">
      <div class="completion-header">
        <div>
          <h2 class="card-title">学生 SQL 完成情况</h2>
          <p class="completion-caption">选择日期范围，查看期间每位学生通过的不同 SQL 题目数量。</p>
        </div>
        <div class="completion-toolbar">
          <el-date-picker
            v-model="completionRange"
            class="completion-date-range"
            type="daterange"
            value-format="YYYY-MM-DD"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            :prefix-icon="Calendar"
            :clearable="false"
            :teleported="false"
          />
          <el-button type="primary" :icon="Search" :loading="completionLoading" @click="queryCompletion">
            查询
          </el-button>
        </div>
      </div>
      <el-table
        v-loading="completionLoading"
        :data="completionList"
        max-height="520"
        empty-text="该范围内暂无学生数据"
      >
        <el-table-column prop="studentNo" label="学号" width="140" />
        <el-table-column prop="realName" label="学生" width="130" />
        <el-table-column prop="groupName" label="班级" min-width="160" />
        <el-table-column label="统计时间" min-width="220">
          <template #default="{ row }">{{ row.startDate }} 至 {{ row.endDate }}</template>
        </el-table-column>
        <el-table-column prop="completedSqlCount" label="完成 SQL 数量" width="150" />
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.scope-line {
  margin-top: -8px;
  color: var(--color-muted);
  font-size: 14px;
}

.completion-card :deep(.el-card__body) {
  padding: 20px;
}

.completion-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 16px;
}

.completion-caption {
  margin-top: -7px;
  color: var(--color-muted);
  font-size: 13px;
}

.completion-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.completion-date-range {
  width: 300px;
  max-width: 100%;
}

@media (max-width: 840px) {
  .completion-header {
    flex-direction: column;
  }

  .completion-toolbar {
    width: 100%;
    justify-content: flex-start;
  }
}

@media (max-width: 560px) {
  .completion-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .completion-toolbar :deep(.completion-date-range) {
    width: 100% !important;
  }

  .completion-card :deep(.el-date-range-picker) {
    width: min(323px, calc(100vw - 16px));
  }

  .completion-card :deep(.el-date-range-picker .el-picker-panel__body) {
    width: 100%;
    min-width: 0;
  }

  .completion-card :deep(.el-date-range-picker__content.is-left) {
    width: 100%;
    border-right: 0;
  }

  .completion-card :deep(.el-date-range-picker__content.is-right) {
    position: absolute;
    inset: 0 0 auto auto;
    width: 0;
    height: 0;
    margin: 0;
    padding: 0;
    border: 0;
    overflow: visible;
  }

  .completion-card :deep(.is-right .el-date-range-picker__header) {
    width: 0;
    height: 0;
    margin: 0;
    padding: 0;
  }

  .completion-card :deep(.is-right .el-date-range-picker__header > div),
  .completion-card :deep(.is-right .el-date-table) {
    display: none;
  }

  .completion-card :deep(.is-right .d-arrow-right),
  .completion-card :deep(.is-right .arrow-right) {
    position: absolute;
    top: 12px;
    z-index: 1;
  }

  .completion-card :deep(.is-right .d-arrow-right) {
    right: 12px;
  }

  .completion-card :deep(.is-right .arrow-right) {
    right: 36px;
  }
}
</style>
