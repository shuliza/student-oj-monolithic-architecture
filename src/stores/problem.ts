import { defineStore } from 'pinia'
import { problemApi, submissionApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import type { Problem, Submission } from '@/types'

export const useProblemStore = defineStore('problem', {
  state: () => ({
    problems: [] as Problem[],
    submissions: [] as Submission[]
  }),
  actions: {
    async fetchProblems() {
      try {
        const result = await problemApi.window({ offset: 0, limit: 40 })
        this.problems = result.items
      } catch {
        this.problems = []
      }
    },
    async fetchSubmissions(params?: { groupName?: string; studentId?: number }) {
      try {
        const auth = useAuthStore()
        this.submissions = auth.isTeacher ? await submissionApi.list(params) : await submissionApi.mine()
      } catch {
        this.submissions = []
      }
    }
  }
})
