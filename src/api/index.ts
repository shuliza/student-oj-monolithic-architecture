import http from './http'
import type { ActivityItem, ClassGroup, Notification, Problem, ProblemAdmin, ProblemAdminPage, ProblemFavoritePage, ProblemSavePayload, ProblemWindow, StudentCompletion, StudentTodaySolved, Submission, Ticket, TicketPage, TicketPriority, TicketStatus, User } from '@/types'

export const authApi = {
  async login(username: string, password: string, role: 'STUDENT' | 'TEACHER') {
    const { data } = await http.post('/auth/login', { username, password, role })
    return {
      token: data.token as string,
      user: mapLoginUser(data)
    }
  },
  async logout() {
    await http.post('/auth/logout')
  },
  async me() {
    const { data } = await http.get('/auth/me')
    return mapLoginUser(data)
  },
  async changePassword(oldPassword: string, newPassword: string) {
    await http.post('/auth/password', { oldPassword, newPassword })
  },
  async updateProfile(payload: { realName?: string; email?: string }) {
    const { data } = await http.put('/auth/profile', payload)
    return mapLoginUser(data)
  }
}

export const problemApi = {
  async list() {
    const { data } = await http.get<Problem[]>('/problem/list')
    return data
  },
  async detail(id: number) {
    const { data } = await http.get<Problem>(`/problem/${id}`)
    return data
  },
  async favorites(afterId?: number) {
    const { data } = await http.get<ProblemFavoritePage>('/problem/favorites', { params: { afterId } })
    return data
  },
  async setFavorite(problemId: number, favorited: boolean) {
    const url = `/problem/${problemId}/favorite`
    await (favorited ? http.put(url) : http.delete(url))
  },
  async window(params: {
    centerId?: number
    offset?: number
    limit?: number
    keyword?: string
    difficulty?: string
    status?: string
    tag?: string
  }) {
    const { data } = await http.get<ProblemWindow>('/problem/window', { params })
    return data
  },
  async difficultyCounts() {
    const { data } = await http.get<Array<{ difficulty: string; problem_count: number }>>('/problem/difficulty-counts')
    return data
  },
  async tags() {
    const { data } = await http.get<string[]>('/problem/tags')
    return data
  },
  async submit(problemId: number, sql: string) {
    const { data } = await http.post<Submission>('/submission/judge', { problemId, sqlContent: sql }, { timeout: 120000 })
    return data
  },
  async run(problemId: number, sql: string) {
    const { data } = await http.post<{
      status: string
      runtimeMs: number
      message: string
      match: boolean
      columns: string[]
      rows: Record<string, unknown>[]
    }>(
      '/submission/run',
      { problemId, sqlContent: sql },
      { timeout: 120000 }
    )
    return data
  }
}

export const submissionApi = {
  async list(params?: { groupName?: string; studentId?: number }) {
    const { data } = await http.get<Submission[]>('/submission/list', { params })
    return data
  },
  async mine(problemId?: number) {
    const { data } = await http.get<Submission[]>('/submission/mine', { params: { problemId } })
    return data
  },
  async get(id: number) {
    const { data } = await http.get<Submission>(`/submission/${id}`)
    return data
  },
  async rejudge(id: number) {
    const { data } = await http.post(`/judge/rejudge/${id}`)
    return data as { submissionId: number; status: string; score: number; runtimeMs: number; message: string }
  }
}

export const statisticsApi = {
  async activity() {
    const { data } = await http.get<ActivityItem[]>('/statistics/me/activity')
    return data
  },
  async overview() {
    const { data } = await http.get('/statistics/me/overview')
    return {
      todaySubmissions: data.todaySubmissions ?? 0,
      acceptedProblems: data.acceptedProblems ?? 0,
      activeDays: data.streakDays ?? 0,
      accuracy: data.accuracy ?? data.passRate ?? 0,
      students: data.students ?? 0,
      problems: data.problems ?? 0,
      submissions: data.submissions ?? 0,
      passRate: data.passRate ?? 0,
      todayAttempted: data.todayAttempted ?? 0,
      todayPassed: data.todayPassed ?? 0
    }
  },
  async teacherActivity(params?: { groupName?: string; studentId?: number }) {
    const { data } = await http.get<ActivityItem[]>('/statistics/teacher/activity', { params })
    return data
  },
  async teacherOverview(params?: { groupName?: string; studentId?: number }) {
    const { data } = await http.get('/statistics/teacher/overview', { params })
    return {
      todaySubmissions: data.todaySubmissions ?? 0,
      acceptedProblems: data.acceptedProblems ?? 0,
      activeDays: data.streakDays ?? 0,
      accuracy: data.accuracy ?? data.passRate ?? 0,
      students: data.students ?? 0,
      problems: data.problems ?? 0,
      submissions: data.submissions ?? 0,
      passRate: data.passRate ?? 0,
      todayAttempted: data.todayAttempted ?? 0,
      todayPassed: data.todayPassed ?? 0
    }
  },
  async teacherTodaySolved(params?: { groupName?: string; studentId?: number }) {
    const { data } = await http.get<StudentTodaySolved[]>('/statistics/teacher/today-solved', { params })
    return data
  },
  async teacherCompletion(params: {
    startDate: string
    endDate: string
    groupName?: string
    studentId?: number
  }) {
    const { data } = await http.get<StudentCompletion[]>('/statistics/teacher/completion', { params })
    return data
  }
}

export const teacherApi = {
  async students() {
    const { data } = await http.get<User[]>('/teacher/students')
    return data
  },
  async createStudent(payload: { username: string; realName: string; studentNo?: string; password?: string; groupName?: string }) {
    await http.post('/teacher/students', payload)
  },
  async updateStudent(id: number, payload: { username?: string; realName: string; studentNo?: string; groupName?: string }) {
    await http.put(`/teacher/students/${id}`, payload)
  },
  async deleteStudent(id: number) {
    await http.delete(`/teacher/students/${id}`)
  },
  async updateStudentStatus(id: number, status: 'ACTIVE' | 'DISABLED') {
    await http.put(`/teacher/students/${id}/status`, { status })
  },
  async resetStudentPassword(id: number, newPassword?: string) {
    await http.post(`/teacher/students/${id}/reset-password`, { newPassword })
  },
  async teachers() {
    const { data } = await http.get<User[]>('/teacher/teachers')
    return data
  },
  async createTeacher(payload: { username: string; realName: string; email?: string; password?: string }) {
    await http.post('/teacher/teachers', payload)
  },
  async updateTeacherStatus(id: number, status: 'ACTIVE' | 'DISABLED') {
    await http.put(`/teacher/teachers/${id}/status`, { status })
  },
  async resetTeacherPassword(id: number, newPassword?: string) {
    await http.post(`/teacher/teachers/${id}/reset-password`, { newPassword })
  },
  async groups() {
    const { data } = await http.get<ClassGroup[]>('/teacher/groups')
    return data
  },
  async problems() {
    return problemApi.list()
  },
  async submissions(params?: { groupName?: string; studentId?: number }) {
    return submissionApi.list(params)
  },
  async exportGrades(request: { groupId?: number; startDate?: string; endDate?: string; format: string }) {
    const { data } = await http.post('/teacher/grades/export', request, { responseType: 'blob' })
    return data
  },
  async exportStudentGrades(studentId: number) {
    const { data } = await http.get(`/teacher/grades/export/student/${studentId}`, { responseType: 'blob' })
    return data
  },
  async createGroup(request: { name: string; teacherName?: string; description?: string }) {
    await http.post('/teacher/groups', request)
  },
  async updateGroup(id: number, request: { name: string; teacherName?: string; description?: string }) {
    await http.put(`/teacher/groups/${id}`, request)
  },
  async deleteGroup(id: number) {
    await http.delete(`/teacher/groups/${id}`)
  },
  async getGroupMembers(groupId: number) {
    const { data } = await http.get<User[]>(`/teacher/groups/${groupId}/members`)
    return data
  },
  async addGroupMembers(groupId: number, studentIds: number[]) {
    await http.post(`/teacher/groups/${groupId}/members`, studentIds)
  },
  async removeGroupMembers(groupId: number, studentIds: number[]) {
    await http.delete(`/teacher/groups/${groupId}/members`, { data: studentIds })
  },
  async exportStudentTemplate() {
    const { data } = await http.get('/teacher/students/template', { responseType: 'blob' })
    return data
  },
  async importStudents(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await http.post('/teacher/students/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    return data
  },
  async exportGroupMembers(groupId: number) {
    const { data } = await http.get(`/teacher/groups/${groupId}/members/export`, { responseType: 'blob' })
    return data
  },
  async importGroupMembers(groupId: number, file: File) {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await http.post(`/teacher/groups/${groupId}/members/import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    return data
  },
  async notifications() {
    const { data } = await http.get<Notification[]>('/teacher/notifications')
    return data
  },
  async createNotification(payload: { title: string; content: string; publishAt?: string; status: string }) {
    const { data } = await http.post<Notification>('/teacher/notifications', payload)
    return data
  },
  async updateNotification(id: number, payload: { title: string; content: string; publishAt?: string; status: string }) {
    const { data } = await http.put<Notification>(`/teacher/notifications/${id}`, payload)
    return data
  },
  async deleteNotification(id: number) {
    await http.delete(`/teacher/notifications/${id}`)
  }
}

export const notificationApi = {
  async list(limit = 30) {
    const { data } = await http.get<Notification[]>('/notifications', {
      params: { limit },
      suppressErrorToast: true
    })
    return data
  },
  async unreadCount() {
    const { data } = await http.get<{ count: number }>('/notifications/unread-count', {
      suppressErrorToast: true
    })
    return data.count
  },
  async markRead(id: number) {
    await http.post(`/notifications/${id}/read`, undefined, { suppressErrorToast: true })
  }
}

const normalizeTicketPage = (data: TicketPage | Ticket[] | { records?: Ticket[]; total?: number; current?: number; size?: number } | null | undefined) => {
  if (!data) return { items: [] as Ticket[], total: 0, page: 1, size: 20 }
  if (Array.isArray(data)) return { items: data, total: data.length, page: 1, size: data.length }
  const source = data as TicketPage & { records?: Ticket[]; current?: number }
  return {
    items: source.items ?? source.records ?? [],
    total: source.total ?? source.items?.length ?? source.records?.length ?? 0,
    page: source.page ?? source.current ?? 1,
    size: source.size ?? source.items?.length ?? source.records?.length ?? 20
  }
}

export const ticketApi = {
  async mine(params?: { page?: number; size?: number }) {
    const { data } = await http.get<TicketPage | Ticket[]>('/tickets', { params })
    return normalizeTicketPage(data)
  },
  async detail(id: number) {
    const { data } = await http.get<Ticket>(`/tickets/${id}`)
    if (!data) throw new Error('工单详情为空')
    return data
  },
  async create(payload: { title: string; content: string; severity: TicketPriority; files?: File[] }) {
    const formData = new FormData()
    formData.append('title', payload.title)
    formData.append('severity', payload.severity)
    formData.append('content', payload.content)
    payload.files?.forEach((file) => formData.append('screenshots', file))
    const { data } = await http.post<Ticket>('/tickets', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 30000
    })
    return data
  },
  async teacherList(params?: { status?: TicketStatus; severity?: TicketPriority; keyword?: string; page?: number; size?: number }) {
    const { data } = await http.get<TicketPage | Ticket[] | { records?: Ticket[] }>('/teacher/tickets', { params })
    return normalizeTicketPage(data)
  },
  async teacherDetail(id: number) {
    const { data } = await http.get<Ticket>(`/teacher/tickets/${id}`)
    if (!data) throw new Error('工单详情为空')
    return data
  },
  async updateTicket(id: number, payload: { title: string; content: string; severity: TicketPriority }) {
    const { data } = await http.put<Ticket>(`/teacher/tickets/${id}`, payload)
    if (!data) throw new Error('工单更新响应为空')
    return data
  },
  async updateStatus(id: number, status: TicketStatus, handlingDescription?: string) {
    const { data } = await http.put<Ticket>(`/teacher/tickets/${id}/status`, { status, handlingDescription })
    if (!data) throw new Error('工单状态更新响应为空')
    return data
  },
  async attachment(url: string, teacher = false) {
    const baseRelativeUrl = url.replace(/^\/api(?=\/)/, '')
    const apiUrl = teacher ? baseRelativeUrl.replace(/^\/tickets\//, '/teacher/tickets/') : baseRelativeUrl
    const { data } = await http.get<Blob>(apiUrl, { responseType: 'blob' })
    return data
  }
}

export const aiApi = {
  async requestSuggestion(request: {
    submissionId: number
    problemId: number
    status: string
    errorMessage?: string
    studentSql: string
  }) {
    const { data } = await http.post('/ai/suggestion', request, { timeout: 30000 })
    return data as { suggestion: string; createdAt?: string }
  },
  async history(problemId: number) {
    const { data } = await http.get('/ai/suggestion/history', { params: { problemId } })
    return data as Array<{ suggestion: string; createdAt?: string }>
  }
}

export const problemAdminApi = {
  async list() {
    const { data } = await http.get<ProblemAdmin[]>('/problem/admin/list')
    return data
  },
  async page(params: { page: number; size: number; keyword?: string }) {
    const { data } = await http.get<ProblemAdminPage>('/problem/admin/page', { params })
    return data
  },
  async detail(id: number) {
    const { data } = await http.get<ProblemAdmin>(`/problem/admin/${id}`)
    return data
  },
  async create(payload: ProblemSavePayload) {
    const { data } = await http.post<ProblemAdmin>('/problem/admin', payload)
    return data
  },
  async update(id: number, payload: ProblemSavePayload) {
    const { data } = await http.put<ProblemAdmin>(`/problem/admin/${id}`, payload)
    return data
  },
  async remove(id: number) {
    await http.delete(`/problem/admin/${id}`)
  },
  async exportTemplate() {
    const { data } = await http.get('/problem/admin/template', { responseType: 'blob' })
    return data
  },
  async importProblems(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    const { data } = await http.post('/problem/admin/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    return data as { imported: number }
  }
}

function mapLoginUser(data: any): User {
  return {
    id: data.userId,
    username: data.username,
    realName: data.realName,
    role: data.role,
    studentNo: data.studentNo,
    email: data.email,
    groupName: data.groupName,
    status: data.status
  }
}
