<script setup lang="ts">
import { ref, onMounted } from 'vue'
import axios from 'axios'

const health = ref<string>('checking...')
const ping = ref<string>('checking...')

onMounted(async () => {
  // 通过 Vite proxy 打到后端
  const h = await axios.get('/health')
  health.value = JSON.stringify(h.data)
  const p = await axios.get('/api/v1/ping')
  ping.value = JSON.stringify(p.data)
})
</script>

<template>
  <main class="placeholder">
    <h1>🗑️ 智能垃圾分类指导系统</h1>
    <p>前台用户端 — M1 脚手架占位页</p>
    <el-card>
      <p>后端健康检查：{{ health }}</p>
      <p>ping 端点：{{ ping }}</p>
    </el-card>
  </main>
</template>

<style scoped>
.placeholder {
  max-width: 720px;
  margin: 64px auto;
  padding: 0 16px;
  text-align: center;
}
h1 {
  color: #2e7d32;
}
</style>