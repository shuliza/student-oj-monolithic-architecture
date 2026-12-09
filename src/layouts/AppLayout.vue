<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import {
  ArrowDown,
  Avatar,
  Bell,
  ChatLineSquare,
  Collection,
  DataAnalysis,
  Download,
  EditPen,
  Expand,
  Fold,
  List,
  Menu as MenuIcon,
  School,
  Star,
  SwitchButton,
  TrendCharts,
  User,
  UserFilled
} from '@element-plus/icons-vue'
import ThemeToggle from '@/components/ui/ThemeToggle.vue'
import { useAuthStore } from '@/stores/auth'
import { getLastSqlProblemId } from '@/utils/lastProblem'
import { notificationApi } from '@/api'
import { renderMarkdown } from '@/utils/markdown'
import type { Notification } from '@/types'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const collapsed = ref(false)
const mobileOpen = ref(false)
const notifications = ref<Notification[]>([])
const notificationOpen = ref(false)
const notificationLoading = ref(false)
const unreadCount = ref(0)
const expandedNotificationIds = ref<Set<number>>(new Set())
let notificationsUnavailable = false

const isTeacherArea = computed(() => route.path.startsWith('/teacher'))
const isSqlWorkspace = computed(() => route.name === 'sql-editor')
const brandTitle = computed(() => 'SQL OJ')
const brandSub = computed(() => (isTeacherArea.value ? '教师工作台' : '学习中心'))

const studentMenus = [
  { label: '学习首页', path: '/student/dashboard', icon: DataAnalysis },
  { label: '题目列表', path: '/student/problems', icon: List },
  { label: '我的收藏', path: '/student/favorites', icon: Star },
  { label: 'SQL 练习', path: '/student/editor', icon: EditPen },
  { label: '活跃统计', path: '/student/activity', icon: TrendCharts },
  { label: '个人中心', path: '/student/profile', icon: User },
  { label: '反馈工单', path: '/student/tickets', icon: ChatLineSquare }
]

const teacherMenus = [
  { label: '数据看板', path: '/teacher/dashboard', icon: DataAnalysis },
  { label: '学生管理', path: '/teacher/students', icon: UserFilled },
  { label: '教师管理', path: '/teacher/teachers', icon: Avatar },
  { label: '学生分组', path: '/teacher/groups', icon: School },
  { label: '题库管理', path: '/teacher/problems', icon: Collection },
  { label: '成绩导出', path: '/teacher/export', icon: Download },
  { label: '通知栏', path: '/teacher/notifications', icon: Bell },
  { label: '工单管理', path: '/teacher/tickets', icon: ChatLineSquare }
]

const menus = computed(() => (isTeacherArea.value ? teacherMenus : studentMenus))
const currentTitle = computed(() => {
  const hit = menus.value.find(
    (m) => route.path === m.path || route.path.startsWith(m.path.replace(/\/\d+$/, '') + '/')
  )
  return (route.meta.title as string) ?? hit?.label ?? 'SQL OJ'
})

const isActive = (path: string) => {
  const base = path.replace(/\/\d+$/, '')
  return route.path === path || route.path.startsWith(base + '/') || route.path.startsWith(path + '/')
}

const navigate = (path: string) => {
  mobileOpen.value = false
  if (path === '/student/editor' || path.startsWith('/student/editor/')) {
    const lastProblemId = getLastSqlProblemId()
    if (lastProblemId) path = `/student/editor/${lastProblemId}`
  }
  router.push(path)
}

const logout = async () => {
  try {
    await ElMessageBox.confirm('确认退出登录？', '提示', { type: 'warning' })
    await auth.logout()
    router.push('/login')
  } catch {}
}

const initials = computed(() => auth.user?.realName?.slice(0, 1) ?? 'U')
const loadNotifications = async () => {
  if (auth.isTeacher || !auth.isLoggedIn || notificationsUnavailable) return
  const session = auth.token
  try {
    const count = await notificationApi.unreadCount()
    if (session === auth.token) unreadCount.value = count
  } catch (error) {
    if (session !== auth.token) return
    // Keep older app images usable while they are being rolled forward to the
    // notification-enabled backend. A missing optional route must not produce
    // a toast every minute or keep issuing requests forever.
    const status = (error as { response?: { status?: number } })?.response?.status
    if (status === 404) {
      notificationsUnavailable = true
      unreadCount.value = 0
    }
  }
}
const toggleNotifications = async () => {
  if (notificationsUnavailable || !auth.isLoggedIn || auth.isTeacher) return
  notificationOpen.value = !notificationOpen.value
  if (!notificationOpen.value) return
  notificationLoading.value = true
  const session = auth.token
  try {
    const list = await notificationApi.list()
    if (session === auth.token) notifications.value = list
  } catch (error) {
    if (session !== auth.token) return
    const status = (error as { response?: { status?: number } })?.response?.status
    if (status === 404) {
      notificationsUnavailable = true
      notifications.value = []
      notificationOpen.value = false
    }
  } finally {
    if (session === auth.token) notificationLoading.value = false
  }
}
const markNotificationRead = async (item: Notification) => {
  if (item.read) return
  const session = auth.token
  await notificationApi.markRead(item.id)
  if (session !== auth.token) return
  item.read = true
  unreadCount.value = Math.max(0, unreadCount.value - 1)
}
const toggleNotification = async (item: Notification) => {
  const session = auth.token
  const expanded = new Set(expandedNotificationIds.value)
  if (expanded.has(item.id)) expanded.delete(item.id)
  else expanded.add(item.id)
  expandedNotificationIds.value = expanded
  try { await markNotificationRead(item) } catch { return }
  if (session === auth.token && item.link) {
    notificationOpen.value = false
    await router.push(item.link)
  }
}
watch(() => auth.token, () => {
  notifications.value = []
  unreadCount.value = 0
  notificationOpen.value = false
  notificationLoading.value = false
  expandedNotificationIds.value = new Set()
  notificationsUnavailable = false
  void loadNotifications()
})
onMounted(loadNotifications)
let notificationTimer: number | undefined
onMounted(() => {
  notificationTimer = window.setInterval(loadNotifications, 60000)
})
onUnmounted(() => {
  if (notificationTimer) window.clearInterval(notificationTimer)
})
</script>

<!-- PLACEHOLDER_TEMPLATE -->
<template>
  <!-- SQL 工作台：全屏沉浸，不套用通用布局 -->
  <div v-if="isSqlWorkspace" class="workspace-shell">
    <router-view />
  </div>

  <div v-else class="layout" :class="{ collapsed }">
    <!-- 移动端遮罩 -->
    <div v-if="mobileOpen" class="scrim" @click="mobileOpen = false"></div>

    <aside class="sidebar" :class="{ open: mobileOpen }">
      <div class="brand">
        <span class="brand-mark">SQL</span>
        <div v-show="!collapsed" class="brand-text">
          <strong>{{ brandTitle }}</strong>
          <span>{{ brandSub }}</span>
        </div>
      </div>

      <nav class="menu">
        <a
          v-for="item in menus"
          :key="item.path"
          class="menu-item"
          :class="{ active: isActive(item.path) }"
          :title="collapsed ? item.label : ''"
          @click="navigate(item.path)"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span v-show="!collapsed">{{ item.label }}</span>
        </a>
      </nav>

      <button class="collapse-btn" type="button" @click="collapsed = !collapsed">
        <el-icon><component :is="collapsed ? Expand : Fold" /></el-icon>
        <span v-show="!collapsed">收起菜单</span>
      </button>
    </aside>

    <div class="main">
      <header class="header">
        <div class="header-left">
          <button class="icon-btn mobile-only" type="button" @click="mobileOpen = true">
            <el-icon><MenuIcon /></el-icon>
          </button>
          <div class="crumb">
            <span class="crumb-root">{{ brandSub }}</span>
            <span class="crumb-sep">/</span>
            <strong class="crumb-current">{{ currentTitle }}</strong>
          </div>
        </div>

        <div class="header-right">
          <button v-if="!isTeacherArea" class="notification-btn" type="button" aria-label="通知" @click="toggleNotifications">
            <el-icon><Bell /></el-icon><span v-if="unreadCount" class="notification-dot">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
          </button>
          <ThemeToggle />
          <el-dropdown trigger="click">
            <div class="user-chip">
              <span class="avatar">{{ initials }}</span>
              <div class="user-meta">
                <strong>{{ auth.user?.realName ?? '用户' }}</strong>
                <span>{{ auth.user?.role ?? 'GUEST' }}</span>
              </div>
              <el-icon class="chev"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item :icon="SwitchButton" @click="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <section class="content">
        <router-view />
      </section>
    </div>
    <div v-if="notificationOpen" class="notification-mask" @click.self="notificationOpen = false">
      <section class="notification-panel" role="dialog" aria-label="通知列表" @click.stop>
        <div class="notification-head"><strong>通知</strong><button type="button" @click="notificationOpen = false">关闭</button></div>
        <div v-loading="notificationLoading" class="notification-list">
          <el-empty v-if="!notificationLoading && !notifications.length" description="暂无通知" />
          <article
            v-for="item in notifications"
            :key="item.id"
            class="notification-item"
            :class="{ unread: !item.read, expanded: expandedNotificationIds.has(item.id) }"
            :aria-expanded="expandedNotificationIds.has(item.id)"
            @click="toggleNotification(item)"
          >
            <div class="notification-item-title"><span>{{ item.title }}</span><i v-if="!item.read"></i></div>
            <time>{{ item.publishAt ?? item.createdAt }}</time>
            <div v-if="expandedNotificationIds.has(item.id)" class="notification-content markdown-body" v-html="renderMarkdown(item.content)"></div>
          </article>
        </div>
      </section>
    </div>
  </div>
</template>
<!-- PLACEHOLDER_TEMPLATE -->

<style scoped>
.notification-btn { position: relative; display: inline-grid; place-items: center; width: 36px; height: 36px; padding: 0; border: 0; border-radius: 9px; background: transparent; color: var(--color-muted); cursor: pointer; }
.notification-btn:hover { background: var(--color-surface-3); color: var(--color-text-strong); }
.notification-btn .el-icon { font-size: 19px; }
.notification-dot { position: absolute; top: -2px; right: -5px; min-width: 17px; height: 17px; padding: 0 4px; border-radius: 99px; background: var(--color-danger); color: #fff; font-size: 10px; line-height: 17px; text-align: center; }
.notification-mask { position: fixed; inset: 0; z-index: var(--z-modal); display: grid; place-items: start end; padding: 72px 28px 28px; background: rgba(15, 23, 42, .36); }
.notification-panel { width: min(460px, calc(100vw - 32px)); max-height: min(680px, calc(100vh - 100px)); overflow: hidden; border: 1px solid var(--color-border); border-radius: var(--radius-lg); background: var(--color-elevated); box-shadow: var(--shadow-raised); }
.notification-head { display: flex; align-items: center; justify-content: space-between; padding: 16px 18px; border-bottom: 1px solid var(--color-border); color: var(--color-text-strong); }
.notification-head button { border: 0; background: transparent; color: var(--color-muted); cursor: pointer; }
.notification-list { max-height: 610px; overflow: auto; padding: 8px; }
.notification-item { padding: 13px 12px; border-bottom: 1px solid var(--color-border); cursor: pointer; }
.notification-item:last-child { border-bottom: 0; }
.notification-item:hover { background: var(--color-surface-2); }
.notification-item-title { display: flex; align-items: center; gap: 7px; color: var(--color-text-strong); font-weight: 700; }
.notification-item-title i { width: 7px; height: 7px; border-radius: 50%; background: var(--color-danger); }
.notification-item time { display: block; margin-top: 4px; color: var(--color-muted); font-size: 12px; }
.notification-content { margin-top: 9px; color: var(--color-text); font-size: 13px; line-height: 1.65; }
.notification-content :deep(p) { margin: 0 0 7px; }
.notification-content :deep(pre) { overflow: auto; padding: 8px; background: var(--color-surface-3); border-radius: 5px; }
.workspace-shell {
  min-height: 100vh;
}

.layout {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  background: var(--color-bg);
}

.layout.collapsed {
  grid-template-columns: 76px minmax(0, 1fr);
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: var(--space-5) var(--space-3);
  background: var(--color-sidebar);
  border-right: 1px solid var(--color-border);
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-2) var(--space-6);
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  flex: 0 0 38px;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.brand-text strong {
  color: var(--color-text-strong);
  font-size: var(--text-md);
  font-weight: 750;
}

.brand-text span {
  color: var(--color-muted);
  font-size: var(--text-xs);
}

.menu {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  flex: 1;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 42px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-sidebar-text);
  font-size: var(--text-base);
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.menu-item .el-icon {
  flex: 0 0 18px;
  font-size: 18px;
}

.menu-item:hover {
  background: var(--color-surface-3);
  color: var(--color-text-strong);
}

.menu-item.active {
  background: var(--color-sidebar-active-bg);
  color: var(--color-sidebar-active-text);
}

.collapse-btn {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 40px;
  padding: 0 var(--space-3);
  margin-top: var(--space-3);
  border: 0;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--color-muted);
  font-size: var(--text-sm);
  font-weight: 600;
  cursor: pointer;
}

.collapse-btn:hover {
  background: var(--color-surface-3);
  color: var(--color-text);
}

.main {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.header {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  height: 64px;
  padding: 0 var(--space-6);
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--color-border);
  background: color-mix(in srgb, var(--color-surface) 85%, transparent);
  backdrop-filter: blur(12px);
}

.header-left,
.header-right {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.crumb {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-base);
}

.crumb-root {
  color: var(--color-muted);
}

.crumb-sep {
  color: var(--color-subtle);
}

.crumb-current {
  color: var(--color-text-strong);
  font-weight: 700;
}

.icon-btn {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-muted);
  cursor: pointer;
  font-size: 18px;
}

.user-chip {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-md);
  cursor: pointer;
}

.user-chip:hover {
  background: var(--color-surface-3);
}

.avatar {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: var(--text-sm);
  font-weight: 700;
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.user-meta strong {
  font-size: var(--text-sm);
  color: var(--color-text-strong);
}

.user-meta span {
  font-size: var(--text-xs);
  color: var(--color-muted);
}

.chev {
  color: var(--color-subtle);
  font-size: 12px;
}

.content {
  flex: 1;
  padding: var(--space-6);
}

.scrim {
  display: none;
}

.mobile-only {
  display: none;
}

@media (max-width: 920px) {
  .layout,
  .layout.collapsed {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    z-index: var(--z-drawer);
    width: 248px;
    transform: translateX(-100%);
    transition: transform 0.22s ease;
  }

  .sidebar.open {
    transform: translateX(0);
    box-shadow: var(--shadow-pop);
  }

  .scrim {
    display: block;
    position: fixed;
    inset: 0;
    z-index: calc(var(--z-drawer) - 1);
    background: rgba(15, 23, 42, 0.45);
  }

  .mobile-only {
    display: grid;
  }

  .user-meta {
    display: none;
  }

  .content {
    padding: var(--space-4);
  }
}
</style>
