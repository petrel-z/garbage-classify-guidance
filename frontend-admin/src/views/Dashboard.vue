<script setup lang="ts">
import { ref, onMounted } from 'vue'
import {
  User,
  Goods,
  ChatDotRound,
  Warning,
} from '@element-plus/icons-vue'
import request from '@/api/request'

const stats = ref({
  total_users: 0,
  total_items: 0,
  total_feedbacks: 0,
  pending_items: 0,
})

const loading = ref(false)

const fetchStats = async () => {
  loading.value = true
  try {
    const res: any = await request.get('/stats/overview')
    stats.value = res.data
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchStats()
})

const cards = [
  {
    title: '总用户数',
    key: 'total_users',
    icon: User,
    color: '#409eff',
  },
  {
    title: '总条目数',
    key: 'total_items',
    icon: Goods,
    color: '#67c23a',
  },
  {
    title: '总反馈数',
    key: 'total_feedbacks',
    icon: ChatDotRound,
    color: '#e6a23c',
  },
  {
    title: '待审核条目',
    key: 'pending_items',
    icon: Warning,
    color: '#f56c6c',
  },
]
</script>

<template>
  <div class="dashboard">
    <h2>仪表盘</h2>

    <el-row :gutter="20" v-loading="loading">
      <el-col :span="6" v-for="card in cards" :key="card.key">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon" :style="{ backgroundColor: card.color + '20', color: card.color }">
              <el-icon :size="32"><component :is="card.icon" /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats[card.key as keyof typeof stats] }}</div>
              <div class="stat-title">{{ card.title }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.dashboard h2 {
  margin-bottom: 20px;
  color: #303133;
}

.stat-card {
  margin-bottom: 20px;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 64px;
  height: 64px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  line-height: 1.2;
}

.stat-title {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}
</style>
