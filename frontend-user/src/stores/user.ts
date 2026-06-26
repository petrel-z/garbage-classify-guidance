import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi, type UserInfo } from '@/api/auth'

export const useUserStore = defineStore('user', () => {
  const token = ref<string | null>(localStorage.getItem('user_token'))
  const userInfo = ref<UserInfo | null>(null)

  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => userInfo.value?.username || '')

  async function login(username: string, password: string) {
    const res: any = await authApi.login({ username, password })
    token.value = res.data.access_token
    localStorage.setItem('user_token', res.data.access_token)
    await fetchUserInfo()
  }

  async function register(username: string, password: string, confirmPassword: string) {
    const res: any = await authApi.register({
      username,
      password,
      confirm_password: confirmPassword,
    })
    token.value = res.data.access_token
    localStorage.setItem('user_token', res.data.access_token)
    await fetchUserInfo()
  }

  async function fetchUserInfo() {
    try {
      const res: any = await authApi.getMe()
      userInfo.value = res.data
    } catch (error) {
      console.error('Failed to fetch user info:', error)
    }
  }

  function logout() {
    token.value = null
    userInfo.value = null
    localStorage.removeItem('user_token')
  }

  // 初始化时如果有 token 则获取用户信息
  if (token.value) {
    fetchUserInfo()
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    username,
    login,
    register,
    fetchUserInfo,
    logout,
  }
})
