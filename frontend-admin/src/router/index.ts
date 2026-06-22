import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import Dashboard from '@/views/Dashboard.vue'

const routes: RouteRecordRaw[] = [
  { path: '/', name: 'dashboard', component: Dashboard },
]

export default createRouter({
  history: createWebHistory('/admin/'),  // 与 base 保持一致
  routes,
})