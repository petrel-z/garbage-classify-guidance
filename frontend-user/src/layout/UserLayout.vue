<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()

const active = ref(0)

const tabs = [
  { path: '/', icon: 'home-o', name: '首页' },
  { path: '/history', icon: 'clock-o', name: '历史' },
  { path: '/feedback', icon: 'chat-o', name: '反馈' },
  { path: '/profile', icon: 'user-o', name: '我的' },
]

watch(
  () => route.path,
  (path) => {
    const index = tabs.findIndex((tab) => tab.path === path)
    if (index !== -1) {
      active.value = index
    }
  },
  { immediate: true }
)

function onTabChange(index: number) {
  router.push(tabs[index].path)
}
</script>

<template>
  <div class="layout">
    <router-view />
    <van-tabbar v-model="active" @change="onTabChange" class="tabbar">
      <van-tabbar-item
        v-for="tab in tabs"
        :key="tab.path"
        :icon="tab.icon"
      >
        {{ tab.name }}
      </van-tabbar-item>
    </van-tabbar>
  </div>
</template>

<style scoped>
.layout {
  min-height: 100vh;
  background: var(--bg-primary);
  padding-bottom: 60px;
}

.tabbar {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
}
</style>
