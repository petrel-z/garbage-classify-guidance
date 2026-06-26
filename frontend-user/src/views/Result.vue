<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import type { RecognizeResult } from '@/api/recognize'

const router = useRouter()
const route = useRoute()

const resultType = ref<string>('text')
const queryText = ref<string>('')
const resultData = ref<RecognizeResult | null>(null)

onMounted(() => {
  resultType.value = (route.query.type as string) || 'text'
  queryText.value = (route.query.queryText as string) || ''

  try {
    const dataStr = route.query.data as string
    if (dataStr) {
      resultData.value = JSON.parse(dataStr)
    }
  } catch (error) {
    console.error('Failed to parse result data:', error)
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
  <div class="result-page">
    <van-nav-bar
      :title="resultType === 'photo' ? '识别结果' : '查询结果'"
      left-arrow
      @click-left="router.back()"
    />

    <div class="content">
      <!-- 查询词 -->
      <div v-if="queryText" class="query-text">
        查询：{{ queryText }}
      </div>

      <!-- 结果列表 -->
      <div v-if="resultData?.items?.length" class="result-list">
        <div
          v-for="(item, index) in resultData.items"
          :key="index"
          class="result-card"
          :class="getCategoryClass(item.category_code)"
        >
          <div class="card-header">
            <div class="category-badge">
              <span class="icon">{{ getCategoryIcon(item.category_code) }}</span>
              <span class="name">{{ item.category_name }}</span>
            </div>
            <span v-if="item.confidence" class="confidence">
              {{ Math.round(item.confidence * 100) }}%
            </span>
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

          <div v-if="item.source === 'llm_generated'" class="ai-badge">
            <van-icon name="magic-stick" /> AI 推测，待审核
          </div>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-else class="empty">
        <van-empty description="暂无识别结果" />
      </div>

      <!-- 操作按钮 -->
      <div class="actions">
        <van-button block plain type="primary" @click="router.push('/')">
          返回首页
        </van-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.result-page {
  min-height: 100vh;
  background: var(--bg-primary);
}

.content {
  padding: 20px;
}

.query-text {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 16px;
  padding: 8px 16px;
  background: var(--primary-bg);
  border-radius: var(--radius-full);
  display: inline-block;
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
  transition: transform var(--duration-fast) var(--ease-smooth);
}

.result-card:active {
  transform: scale(0.98);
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
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.category-badge {
  display: flex;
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

.confidence {
  font-size: 12px;
  color: var(--text-muted);
  padding: 4px 8px;
  background: var(--bg-primary);
  border-radius: var(--radius-full);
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

.ai-badge {
  margin-top: 16px;
  padding: 8px 12px;
  background: #FFF3E0;
  border-radius: var(--radius-sm);
  font-size: 12px;
  color: #E65100;
  display: flex;
  align-items: center;
  gap: 4px;
}

.empty {
  padding: 40px 0;
}

.actions {
  margin-top: 24px;
}
</style>
