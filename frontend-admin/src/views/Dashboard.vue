<script setup lang="ts">
import { ref, onMounted } from 'vue'
import axios from 'axios'

const health = ref<string>('checking...')

onMounted(async () => {
  const h = await axios.get('/health')
  health.value = JSON.stringify(h.data)
})
</script>

<template>
  <main class="placeholder">
    <h1>⚙️ 后台管理端</h1>
    <p>M1 脚手架占位页</p>
    <el-card>
      <p>后端健康检查：{{ health }}</p>
    </el-card>
  </main>
</template>

<style scoped>
.placeholder {
  max-width: 720px;
  margin: 64px auto;
  padding: 0 16px;
}
h1 {
  color: #1565c0;
}
</style>