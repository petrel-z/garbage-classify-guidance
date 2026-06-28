<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { showLoadingToast, closeToast, showToast } from 'vant'
import { useCityStore } from '@/stores/city'
import { useUserStore } from '@/stores/user'
import { recognizeApi, type RecognizeResult } from '@/api/recognize'

const router = useRouter()
const cityStore = useCityStore()
const userStore = useUserStore()

const searchText = ref('')
const showCityPicker = ref(false)
const loading = ref(false)

onMounted(() => {
  cityStore.fetchCities()
})

function onSearch() {
  if (loading.value) return
  if (!searchText.value.trim()) {
    showToast('请输入垃圾名称')
    return
  }
  if (!cityStore.currentCityId) {
    showToast('请先选择城市')
    return
  }

  loading.value = true
  showLoadingToast({ message: '查询中...', forbidClick: true })

  recognizeApi
    .byText(searchText.value, cityStore.currentCityId)
    .then((res: any) => {
      closeToast()
      // 跳转到结果页，传递数据
      const data: RecognizeResult = res.data
      router.push({
        path: '/result',
        query: {
          type: 'text',
          queryText: searchText.value,
          data: JSON.stringify(data),
        },
      })
    })
    .catch(() => {
      closeToast()
    })
    .finally(() => {
      loading.value = false
    })
}

function goCamera() {
  router.push('/camera')
}

function selectCity(city: { id: number; name: string }) {
  cityStore.setCurrentCity(city.id)
  showCityPicker.value = false
  showToast(`已切换到${city.name}`)
}
</script>

<template>
  <div class="home">
    <!-- 顶部渐变区域 -->
    <div class="hero-section">
      <div class="greeting">
        <span class="wave">👋</span>
        <span>{{ userStore.username ? `${userStore.username}，` : '' }}你好！</span>
      </div>
      <h1 class="title">垃圾分类指导</h1>
      <p class="subtitle">拍照或搜索，轻松分类</p>

      <!-- 搜索框 -->
      <div class="search-wrapper">
        <van-search
          v-model="searchText"
          placeholder="输入垃圾名称，如：塑料瓶"
          shape="round"
          show-action
          :disabled="loading"
          @search="onSearch"
        >
          <template #action>
            <span @click="onSearch">{{ loading ? '查询中...' : '搜索' }}</span>
          </template>
        </van-search>
      </div>
    </div>

    <!-- 拍照按钮 -->
    <div class="camera-section">
      <div class="camera-btn" @click="goCamera">
        <div class="camera-icon">
          <van-icon name="photograph" size="48" color="#fff" />
        </div>
        <span class="camera-text">拍照识别</span>
        <span class="camera-hint">对准垃圾拍一张</span>
      </div>
    </div>

    <!-- 当前城市 -->
    <div class="city-bar" @click="showCityPicker = true">
      <van-icon name="location-o" />
      <span>{{ cityStore.currentCity?.name || '选择城市' }}</span>
      <van-icon name="arrow" />
    </div>

    <!-- 城市选择器 -->
    <van-action-sheet v-model:show="showCityPicker" title="选择城市">
      <div class="city-list">
        <div
          v-for="city in cityStore.cities"
          :key="city.id"
          class="city-item"
          :class="{ active: city.id === cityStore.currentCityId }"
          @click="selectCity(city)"
        >
          <span>{{ city.name }}</span>
          <van-icon v-if="city.id === cityStore.currentCityId" name="success" color="#2D6A4F" />
        </div>
      </div>
    </van-action-sheet>
  </div>
</template>

<style scoped>
.home {
  min-height: 100vh;
  background: var(--bg-primary);
}

.hero-section {
  background: linear-gradient(180deg, var(--primary-bg) 0%, var(--bg-primary) 100%);
  padding: 20px 20px 40px;
}

.greeting {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.wave {
  display: inline-block;
  animation: wave 1.5s ease-in-out infinite;
}

@keyframes wave {
  0%, 100% { transform: rotate(0); }
  25% { transform: rotate(20deg); }
  75% { transform: rotate(-10deg); }
}

.title {
  font-size: 32px;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 8px;
}

.subtitle {
  font-size: 16px;
  color: var(--text-secondary);
  margin-bottom: 20px;
}

.search-wrapper {
  margin: 0 -20px;
}

.search-wrapper :deep(.van-search) {
  background: transparent;
}

.camera-section {
  display: flex;
  justify-content: center;
  margin: -20px 0 24px;
}

.camera-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  cursor: pointer;
}

.camera-icon {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 24px rgba(45, 106, 79, 0.3);
  transition: transform var(--duration-fast) var(--ease-bounce);
}

.camera-btn:active .camera-icon {
  transform: scale(0.95);
}

.camera-text {
  margin-top: 12px;
  font-size: 18px;
  font-weight: 600;
  color: var(--primary);
}

.camera-hint {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-muted);
}

.city-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 16px 20px;
  margin: 0 20px;
  background: var(--bg-card);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  cursor: pointer;
  transition: box-shadow var(--duration-fast) var(--ease-smooth);
}

.city-bar:active {
  box-shadow: var(--shadow-md);
}

.city-list {
  padding: 16px;
}

.city-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--duration-fast) var(--ease-smooth);
}

.city-item:active {
  background: var(--primary-bg);
}

.city-item.active {
  background: var(--primary-bg);
  color: var(--primary);
  font-weight: 500;
}
</style>
