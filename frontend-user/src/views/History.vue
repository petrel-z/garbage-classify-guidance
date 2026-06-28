<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { showConfirmDialog, showToast, showLoadingToast, closeToast } from 'vant'
import { historyApi, type HistoryItem } from '@/api/history'

const router = useRouter()

const list = ref<HistoryItem[]>([])
const loading = ref(false)
const finished = ref(false)
const page = ref(1)
const pageSize = 20

async function onLoad() {
  try {
    const res: any = await historyApi.list(page.value, pageSize)
    const items = res.data.items || []
    list.value.push(...items)

    if (items.length < pageSize) {
      finished.value = true
    } else {
      page.value++
    }
  } catch (error) {
    finished.value = true
  } finally {
    loading.value = false
  }
}

async function onDelete(item: HistoryItem) {
  try {
    await showConfirmDialog({
      title: '确认删除',
      message: '删除后不可恢复，确定要删除吗？',
    })

    showLoadingToast({ message: '删除中...', forbidClick: true })
    await historyApi.delete(item.id)
    closeToast()

    list.value = list.value.filter((h) => h.id !== item.id)
    showToast('已删除')
  } catch (error) {
    closeToast()
  }
}

function goDetail(item: HistoryItem) {
  router.push(`/history/${item.id}`)
}

function formatTime(dateStr: string): string {
  const date = new Date(dateStr)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))

  if (days === 0) {
    const hours = Math.floor(diff / (1000 * 60 * 60))
    if (hours === 0) {
      const minutes = Math.floor(diff / (1000 * 60))
      return minutes <= 0 ? '刚刚' : `${minutes}分钟前`
    }
    return `${hours}小时前`
  } else if (days === 1) {
    return '昨天'
  } else if (days < 7) {
    return `${days}天前`
  } else {
    return `${date.getMonth() + 1}/${date.getDate()}`
  }
}

function getFirstItemName(item: HistoryItem): string {
  const name = item.result_json?.items?.[0]?.name
  return name || item.query_text || '未知物品'
}

function getCategoryCode(item: HistoryItem): string {
  return item.result_json?.items?.[0]?.category_code || 'dry'
}
</script>

<template>
  <div class="history-page">
    <van-nav-bar title="历史记录" />

    <div class="content">
      <van-list
        v-model:loading="loading"
        :finished="finished"
        finished-text="没有更多了"
        @load="onLoad"
      >
        <div v-if="list.length === 0 && !loading" class="empty">
          <van-empty description="暂无历史记录" />
        </div>

        <div
          v-for="item in list"
          :key="item.id"
          class="history-item"
          @click="goDetail(item)"
        >
          <!-- 图片缩略图 -->
          <div v-if="item.image_url" class="item-thumb">
            <img :src="item.image_url" alt="识别图片" />
          </div>
          <div
            v-else
            class="category-bar"
            :class="`category-${getCategoryCode(item)}`"
          />
          <div class="item-content">
            <div class="item-header">
              <span class="item-name">{{ getFirstItemName(item) }}</span>
              <span class="item-time">{{ formatTime(item.created_at) }}</span>
            </div>
            <div class="item-meta">
              <van-icon :name="item.query_type === 'photo' ? 'photograph' : 'search'" />
              <span>{{ item.query_type === 'photo' ? '拍照识别' : '文字查询' }}</span>
              <span v-if="item.result_json?.items?.length > 1" class="item-count">
                · {{ item.result_json.items.length }}个物品
              </span>
            </div>
          </div>
          <van-button
            icon="delete-o"
            size="small"
            plain
            type="danger"
            @click.stop="onDelete(item)"
          />
        </div>
      </van-list>
    </div>
  </div>
</template>

<style scoped>
.history-page {
  min-height: 100vh;
  background: var(--bg-primary);
}

.content {
  padding: 16px;
}

.empty {
  padding: 40px 0;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 12px;
  background: var(--bg-card);
  border-radius: var(--radius-md);
  padding: 16px;
  margin-bottom: 12px;
  box-shadow: var(--shadow-sm);
  transition: transform var(--duration-fast) var(--ease-smooth);
}

.history-item:active {
  transform: scale(0.98);
}

.item-thumb {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-md);
  overflow: hidden;
  flex-shrink: 0;
}

.item-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.category-bar {
  width: 4px;
  height: 40px;
  border-radius: 2px;
}

.item-count {
  color: var(--primary);
}

.category-bar.category-recyclable {
  background: var(--category-recyclable);
}

.category-bar.category-hazardous {
  background: var(--category-hazardous);
}

.category-bar.category-wet {
  background: var(--category-wet);
}

.category-bar.category-dry {
  background: var(--category-dry);
}

.item-content {
  flex: 1;
}

.item-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.item-name {
  font-size: 16px;
  font-weight: 500;
  color: var(--text-primary);
}

.item-time {
  font-size: 12px;
  color: var(--text-muted);
}

.item-meta {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
}
</style>
