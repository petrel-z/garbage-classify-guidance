<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'
import { useUserStore } from '@/stores/user'
import { useCityStore } from '@/stores/city'

const router = useRouter()
const userStore = useUserStore()
const cityStore = useCityStore()

const showCityPicker = ref(false)

onMounted(() => {
  cityStore.fetchCities()
})

function selectCity(city: { id: number; name: string }) {
  cityStore.setCurrentCity(city.id)
  showCityPicker.value = false
  showToast(`已切换到${city.name}`)
}

async function onLogout() {
  try {
    await showConfirmDialog({
      title: '确认退出',
      message: '确定要退出登录吗？',
    })
    userStore.logout()
    showToast('已退出登录')
    router.push('/login')
  } catch (error) {
    // 用户取消
  }
}
</script>

<template>
  <div class="profile-page">
    <van-nav-bar title="个人中心" />

    <div class="content">
      <!-- 用户信息卡片 -->
      <div class="user-card">
        <div class="avatar">
          <van-icon name="user-o" size="32" color="#fff" />
        </div>
        <div class="user-info">
          <h3>{{ userStore.username || '未登录' }}</h3>
          <p>ID: {{ userStore.userInfo?.id || '-' }}</p>
        </div>
      </div>

      <!-- 功能列表 -->
      <div class="menu-card">
        <van-cell-group>
          <van-cell
            title="当前城市"
            :value="cityStore.currentCity?.name || '未选择'"
            is-link
            @click="showCityPicker = true"
          />
          <van-cell
            title="历史记录"
            is-link
            @click="router.push('/history')"
          />
          <van-cell
            title="意见反馈"
            is-link
            @click="router.push('/feedback')"
          />
        </van-cell-group>
      </div>

      <!-- 退出按钮 -->
      <div class="logout-btn">
        <van-button block plain type="danger" @click="onLogout">
          退出登录
        </van-button>
      </div>

      <!-- 版本信息 -->
      <div class="version">
        <p>智能垃圾分类指导系统 v1.0</p>
      </div>
    </div>

    <!-- 城市选择器 -->
    <van-action-sheet v-model:show="showCityPicker" title="切换城市">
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
.profile-page {
  min-height: 100vh;
  background: var(--bg-primary);
}

.content {
  padding: 20px;
}

.user-card {
  display: flex;
  align-items: center;
  gap: 16px;
  background: linear-gradient(135deg, var(--primary) 0%, var(--primary-light) 100%);
  border-radius: var(--radius-lg);
  padding: 24px 20px;
  margin-bottom: 20px;
  box-shadow: var(--shadow-lg);
}

.avatar {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
}

.user-info h3 {
  font-size: 20px;
  font-weight: 700;
  color: #fff;
  margin-bottom: 4px;
}

.user-info p {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.8);
}

.menu-card {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  overflow: hidden;
  margin-bottom: 20px;
  box-shadow: var(--shadow-sm);
}

.menu-card :deep(.van-cell) {
  padding: 16px;
}

.logout-btn {
  margin-bottom: 20px;
}

.version {
  text-align: center;
  padding: 20px 0;
}

.version p {
  font-size: 12px;
  color: var(--text-muted);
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
