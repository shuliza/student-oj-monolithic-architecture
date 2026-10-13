const LAST_SQL_PROBLEM_PREFIX = 'sql-last-problem:'

function currentStudentKey() {
  try {
    const user = JSON.parse(localStorage.getItem('user') ?? 'null') as { id?: number; role?: string } | null
    if (!user?.id || user.role !== 'STUDENT') return null
    return `${LAST_SQL_PROBLEM_PREFIX}${user.id}`
  } catch {
    return null
  }
}

export function getLastSqlProblemId() {
  const key = currentStudentKey()
  if (!key) return null
  const value = Number(localStorage.getItem(key))
  return Number.isInteger(value) && value > 0 ? value : null
}

export function rememberLastSqlProblem(problemId: number) {
  const key = currentStudentKey()
  if (!key || !Number.isInteger(problemId) || problemId <= 0) return
  try {
    localStorage.setItem(key, String(problemId))
  } catch {
    // localStorage 不可用时不影响正常练习。
  }
}
