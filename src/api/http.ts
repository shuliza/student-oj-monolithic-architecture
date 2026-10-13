import axios from 'axios'
import { ElMessage } from 'element-plus'

declare module 'axios' {
  interface AxiosRequestConfig {
    /** Optional APIs (such as notifications) may be absent on older servers. */
    suppressErrorToast?: boolean
  }
}

const http = axios.create({
  baseURL: '/api',
  // Read-only requests should fail fast, while judge/run calls override this
  // with their longer per-request timeout in api/index.ts.
  timeout: 15000
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const message = error.response?.data?.message ?? error.response?.data?.error ?? error.message ?? '请求失败'
    const suppressErrorToast = Boolean(error.config?.suppressErrorToast)
    // Run/submit callers render a specific timeout message and restore their
    // buttons in finally; avoid showing a second generic toast here.
    const judgeTimeout = (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT')
      && /\/submission\/(run|judge)/.test(String(error.config?.url ?? ''))
    if (judgeTimeout) {
      return Promise.reject(error)
    }
    if (status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      ElMessage.error('登录已失效，请重新登录')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    } else if (!suppressErrorToast) {
      ElMessage.error(message)
    }
    return Promise.reject(error)
  }
)

export default http
