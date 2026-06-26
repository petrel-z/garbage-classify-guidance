<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)

async function onRegister() {
  if (!username.value.trim()) {
    showToast('请输入用户名')
    return
  }
  if (username.value.length < 3) {
    showToast('用户名至少3个字符')
    return
  }
  if (password.value.length < 8) {
    showToast('密码至少8位')
    return
  }
  if (password.value !== confirmPassword.value) {
    showToast('两次密码不一致')
    return
  }

  loading.value = true
  try {
    await userStore.register(username.value, password.value, confirmPassword.value)
    showToast('注册成功')
    router.push('/')
  } catch (error) {
    // 错误已在拦截器处理
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="register-page">
    <div class="hero">
      <div class="logo">🌱</div>
      <h1>创建账号</h1>
      <p>加入环保行动</p>
    </div>

    <div class="form-card">
      <van-form @submit="onRegister">
        <van-cell-group inset>
          <van-field
            v-model="username"
            label="用户名"
            placeholder="至少3个字符"
            :rules="[{ required: true, message: '请输入用户名' }]"
          />
          <van-field
            v-model="password"
            type="password"
            label="密码"
            placeholder="至少8位"
            :rules="[{ required: true, message: '请输入密码' }]"
          />
          <van-field
            v-model="confirmPassword"
            type="password"
            label="确认密码"
            placeholder="再次输入密码"
            :rules="[{ required: true, message: '请确认密码' }]"
          />
        </van-cell-group>

        <div class="btn-group">
          <van-button
            block
            type="primary"
            native-type="submit"
            :loading="loading"
            loading-text="注册中..."
          >
            注册
          </van-button>
          <van-button
            block
            plain
            type="primary"
            @click="router.push('/login')"
          >
            已有账号？去登录
          </van-button>
        </div>
      </van-form>
    </div>
  </div>
</template>

<style scoped>
.register-page {
  min-height: 100vh;
  background: linear-gradient(180deg, var(--primary-bg) 0%, var(--bg-primary) 100%);
  padding: 0 20px;
}

.hero {
  text-align: center;
  padding: 80px 0 40px;
}

.logo {
  font-size: 64px;
  margin-bottom: 16px;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

.hero h1 {
  font-size: 28px;
  color: var(--primary);
  margin-bottom: 8px;
  font-weight: 700;
}

.hero p {
  font-size: 16px;
  color: var(--text-secondary);
}

.form-card {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  padding: 24px 16px;
  margin-top: 20px;
}

.btn-group {
  margin-top: 24px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
</style>
