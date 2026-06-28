<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { historyApi, type HistoryItem } from '@/api/history'

const router = useRouter()
const route = useRoute()

const history = ref<HistoryItem | null>(null)
const loading = ref(true)

onMounted(async () => {
  const id = Number(route.params.id)
  if (!id) {
    loading.value = false
    return
  }

  try {
    const res: any = await historyApi.detail(id)
    history.value = res.data
  } catch (error) {
    console.error('Failed to load history detail:', error)
  } finally {
    loading.value = false
  }
})

function getCategoryClass(code: string): string {
  return `category-${code}`
}

function getCategoryIcon(code: string): string {
  const icons: Record<string, string> = {
    recyclable: '♻️',
    hazardous: '☢️',
    wet: '🥬',
    dry: '🗑️',
  }
  return icons[code] || '📦'
}
</script>

<template>
  <div class="detail-page">
    <van-nav-bar title="历史详情" left-arrow @click-left="router.back()" />

    <div v-if="loading" class="loading">
      <van-loading type="spinner" />
    </div>

    <div v-else-if="history" class="content">
      <!-- 拍照识别：展示图片 -->
      <div v-if="history.query_type === 'photo'">
        <div v-if="history.image_url" class="image-preview">
          <img :src="history.image_url" alt="识别图片" />
        </div>
        <div class="query-tag">
          <van-icon name="photograph" />
          <span>拍照识别</span>
        </div>
      </div>

      <!-- 文字查询：展示查询词 -->
      <div v-else class="query-info">
        <van-icon name="search" />
        <span>文字查询：{{ history.query_text }}</span>
      </div>

      <!-- 结果列表 -->
      <div class="result-list">
        <div
          v-for="(item, index) in history.result_json?.items"
          :key="index"
          class="result-card"
          :class="getCategoryClass(item.category_code)"
        >
          <div class="card-header">
            <div class="category-badge">
              <span class="icon">{{ getCategoryIcon(item.category_code) }}</span>
              <span class="name">{{ item.category_name }}</span>
            </div>
          </div>

          <h3 class="item-name">{{ item.name }}</h3>
          <p class="definition">{{ item.definition }}</p>

          <div class="details">
            <div class="detail-item">
              <van-icon name="guide-o" />
              <span>{{ item.processing_method }}</span>
            </div>
            <div v-if="item.disposal_notes" class="detail-item warning">
              <van-icon name="warning-o" />
              <span>{{ item.disposal_notes }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="empty">
      <van-empty description="历史记录不存在" />
    </div>
  </div>
</template>

<style scoped>
.detail-page {
  min-height: 100vh;
  background: var(--bg-primary);
}

.loading {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 200px;
}

.content {
  padding: 20px;
}

.query-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 16px;
  padding: 12px 16px;
  background: var(--primary-bg);
  border-radius: var(--radius-md);
}

.query-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 16px;
  padding: 6px 12px;
  background: var(--primary-bg);
  border-radius: var(--radius-full);
}

.image-preview {
  margin-bottom: 20px;
  border-radius: var(--radius-lg);
  overflow: hidden;
  box-shadow: var(--shadow-md);
}

.image-preview img {
  width: 100%;
  display: block;
  max-height: 300px;
  object-fit: cover;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.result-card {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  padding: 20px;
  box-shadow: var(--shadow-md);
  border-left: 4px solid;
}

.result-card.category-recyclable {
  border-left-color: var(--category-recyclable);
}

.result-card.category-hazardous {
  border-left-color: var(--category-hazardous);
}

.result-card.category-wet {
  border-left-color: var(--category-wet);
}

.result-card.category-dry {
  border-left-color: var(--category-dry);
}

.card-header {
  margin-bottom: 12px;
}

.category-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px;
  background: var(--primary-bg);
  border-radius: var(--radius-full);
}

.category-badge .icon {
  font-size: 16px;
}

.category-badge .name {
  font-size: 14px;
  font-weight: 500;
  color: var(--primary);
}

.item-name {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.definition {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 16px;
}

.details {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.detail-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 14px;
  color: var(--text-primary);
}

.detail-item.warning {
  color: var(--accent-coral);
}

.empty {
  padding: 40px 0;
}
</style>
