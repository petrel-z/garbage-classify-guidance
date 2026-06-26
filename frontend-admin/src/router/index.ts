import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import AdminLayout from '@/layout/AdminLayout.vue'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: AdminLayout,
    meta: { requiresAuth: true },
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘' },
      },
      {
        path: 'cities',
        name: 'cities',
        component: () => import('@/views/CityManage.vue'),
        meta: { title: '城市管理' },
      },
      {
        path: 'categories',
        name: 'categories',
        component: () => import('@/views/CategoryManage.vue'),
        meta: { title: '分类管理' },
      },
      {
        path: 'items',
        name: 'items',
        component: () => import('@/views/ItemManage.vue'),
        meta: { title: '条目管理' },
      },
      {
        path: 'feedbacks',
        name: 'feedbacks',
        component: () => import('@/views/FeedbackManage.vue'),
        meta: { title: '反馈管理' },
      },
      {
        path: 'audit-logs',
        name: 'audit-logs',
        component: () => import('@/views/AuditLog.vue'),
        meta: { title: '审计日志' },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory('/admin/'),
  routes,
})

// 路由守卫：检查登录状态
router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('admin_token')

  if (to.meta.requiresAuth !== false && !token) {
    // 需要登录但未登录，跳转登录页
    next('/login')
  } else if (to.path === '/login' && token) {
    // 已登录访问登录页，跳转仪表盘
    next('/dashboard')
  } else {
    next()
  }
})

export default router
