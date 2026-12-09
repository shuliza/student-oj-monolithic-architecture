export type UserRole = 'STUDENT' | 'TEACHER' | 'ADMIN'

export interface User {
  id: number
  username: string
  realName: string
  role: UserRole
  studentNo?: string
  email?: string
  groupName?: string
  status: 'ACTIVE' | 'DISABLED'
}

export interface Problem {
  id: number
  title: string
  difficulty: 'EASY' | 'MEDIUM' | 'HARD'
  tags: string[]
  status: 'TODO' | 'ACCEPTED' | 'FAILED'
  passRate: number
  submissions: number
  description: string
  sampleInput: string
  sampleOutput: string
  favorited?: boolean
}

export interface ProblemFavoritePage {
  items: Array<{ id: number; title: string; difficulty: 'EASY' | 'MEDIUM' | 'HARD' }>
  nextCursor: number | null
}

export interface Submission {
  id: number
  problemId: number
  problemTitle: string
  userId: number
  userName: string
  status: 'ACCEPTED' | 'WRONG_ANSWER' | 'TIME_LIMIT' | 'TIME_LIMIT_EXCEEDED' | 'RESULT_LIMIT_EXCEEDED' | 'SYSTEM_BUSY' | 'TESTCASE_CONFIGURATION_ERROR' | 'RUNTIME_ERROR' | 'WA' | 'TLE' | 'RE' | 'PENDING'
  score: number
  runtimeMs: number
  submittedAt: string
  message?: string
  caseResults?: SubmissionCaseResult[]
}

export interface SubmissionCaseResult {
  ordinal: number
  label: string
  status: Submission['status']
  runtimeMs: number
  message?: string
  match: boolean
  columns: string[]
  rows: Record<string, unknown>[]
  expectedColumns: string[]
  expectedRows: Record<string, unknown>[]
}

export interface ActivityItem {
  date: string
  count: number
}

export interface ClassGroup {
  id: number
  name: string
  teacherName: string
  studentCount: number
  description: string
}

export interface StudentTodaySolved {
  userId: number
  studentNo: string
  realName: string
  groupName: string
  todaySolved: number
}

export interface StudentCompletion {
  userId: number
  studentNo: string
  realName: string
  groupName: string
  startDate: string
  endDate: string
  completedSqlCount: number
}

export interface ProblemAdmin {
  id: number
  title: string
  difficulty: 'EASY' | 'MEDIUM' | 'HARD'
  tags: string[]
  description: string
  sampleInput: string
  sampleOutput: string
  answerSql: string
  testcases: string[]
  status: number
  submissions?: number
  passRate?: number
}

export interface ProblemAdminPage {
  items: ProblemAdmin[]
  total: number
  page: number
  pageSize: number
}

export interface ProblemWindow {
  items: Problem[]
  total: number
  offset: number
  hasPrevious: boolean
  hasNext: boolean
}

export interface ProblemSavePayload {
  title: string
  difficulty: string
  tags: string[]
  description: string
  sampleInput: string
  sampleOutput: string
  answerSql: string
  testcases: string[]
  status: number
}

export interface Notification {
  id: number
  title: string
  content: string
  link?: string
  publishAt?: string
  status: 'DRAFT' | 'SCHEDULED' | 'PUBLISHED'
  createdAt?: string
  read: boolean
}

export type TicketPriority = 'SEVERE' | 'MODERATE' | 'SUGGESTION'
export type TicketStatus = 'UNREVIEWED' | 'IN_PROGRESS' | 'PLANNED' | 'REJECTED' | 'RESOLVED'

export interface TicketAttachment {
  id: number
  originalName: string
  downloadUrl: string
  contentType?: string
  fileSize?: number
}

export interface TicketEvent {
  id: number
  fromStatus?: TicketStatus
  toStatus: TicketStatus
  changedBy?: number
  changedByName?: string
  note?: string
  createdAt: string
}

export interface Ticket {
  id: number
  title: string
  content: string
  originalContent?: string
  severity: TicketPriority
  status: TicketStatus
  studentId?: number
  studentName?: string
  studentUsername?: string
  handlerId?: number
  handlerName?: string
  attachments?: TicketAttachment[]
  handlingDescription?: string
  createdAt: string
  updatedAt?: string
  history?: TicketEvent[]
}

export interface TicketPage {
  items: Ticket[]
  total: number
  page: number
  size: number
}
