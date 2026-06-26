<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast, showLoadingToast, closeToast } from 'vant'
import { useCityStore } from '@/stores/city'
import { recognizeApi, type RecognizeResult } from '@/api/recognize'

const router = useRouter()
const cityStore = useCityStore()

const fileInput = ref<HTMLInputElement | null>(null)
const previewUrl = ref<string | null>(null)
const selectedFile = ref<File | null>(null)
const loading = ref(false)

function triggerFileInput() {
  fileInput.value?.click()
}

function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  // 验证文件大小 (≤ 5MB)
  if (file.size > 5 * 1024 * 1024) {
    showToast('图片过大，请压缩后重试')
    return
  }

  // 验证文件类型
  if (!['image/jpeg', 'image/png', 'image/jpg'].includes(file.type)) {
    showToast('仅支持 JPG/PNG 格式')
    return
  }

  selectedFile.value = file
  previewUrl.value = URL.createObjectURL(file)
}

function clearSelection() {
  selectedFile.value = null
  previewUrl.value = null
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

async function onSubmit() {
  if (!selectedFile.value) {
    showToast('请先选择图片')
    return
  }
  if (!cityStore.currentCityId) {
    showToast('请先选择城市')
    return
  }

  loading.value = true
  showLoadingToast({ message: '识别中...', forbidClick: true })

  try {
    const res: any = await recognizeApi.byImage(selectedFile.value, cityStore.currentCityId)
    closeToast()
    const data: RecognizeResult = res.data
    router.push({
      path: '/result',
      query: {
        type: 'photo',
        data: JSON.stringify(data),
      },
    })
  } catch (error) {
    closeToast()
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="camera-page">
    <van-nav-bar title="拍照识别" left-arrow @click-left="router.back()" />

    <div class="content">
      <!-- 预览区域 -->
      <div v-if="previewUrl" class="preview-area">
        <img :src="previewUrl" alt="预览" class="preview-image" />
        <van-button
          icon="cross"
          size="small"
          round
          class="clear-btn"
          @click="clearSelection"
        />
      </div>

      <!-- 上传区域 -->
      <div v-else class="upload-area" @click="triggerFileInput">
        <van-icon name="photograph" size="48" color="#95D5B2" />
        <p>点击选择图片</p>
        <span>支持 JPG/PNG，≤ 5MB</span>
      </div>

      <input
        ref="fileInput"
        type="file"
        accept="image/jpeg,image/png"
        style="display: none"
        @change="onFileChange"
      />

      <!-- 提交按钮 -->
      <div class="btn-group">
        <van-button
          block
          type="primary"
          :loading="loading"
          loading-text="识别中..."
          :disabled="!selectedFile"
          @click="onSubmit"
        >
          开始识别
        </van-button>
      </div>

      <!-- 提示 -->
      <div class="tips">
        <h4>拍照小贴士</h4>
        <ul>
          <li>📷 尽量拍摄单个垃圾物品</li>
          <li>💡 光线充足，避免反光</li>
          <li>🎯 对准物品，保持清晰</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<style scoped>
.camera-page {
  min-height: 100vh;
  background: var(--bg-primary);
}

.content {
  padding: 20px;
}

.preview-area {
  position: relative;
  border-radius: var(--radius-lg);
  overflow: hidden;
  margin-bottom: 20px;
}

.preview-image {
  width: 100%;
  height: 300px;
  object-fit: cover;
}

.clear-btn {
  position: absolute;
  top: 12px;
  right: 12px;
}

.upload-area {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  border: 2px dashed var(--primary-lighter);
  border-radius: var(--radius-lg);
  background: var(--bg-card);
  cursor: pointer;
  margin-bottom: 20px;
  transition: border-color var(--duration-fast) var(--ease-smooth);
}

.upload-area:active {
  border-color: var(--primary);
}

.upload-area p {
  margin-top: 12px;
  font-size: 16px;
  color: var(--text-primary);
}

.upload-area span {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-muted);
}

.btn-group {
  margin-bottom: 24px;
}

.tips {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  padding: 20px;
}

.tips h4 {
  font-size: 16px;
  color: var(--primary);
  margin-bottom: 12px;
}

.tips ul {
  list-style: none;
  padding: 0;
}

.tips li {
  padding: 8px 0;
  font-size: 14px;
  color: var(--text-secondary);
}
</style>
