<script setup lang="ts">
import { ref } from 'vue'
import { showToast, showLoadingToast, closeToast } from 'vant'
import { feedbackApi } from '@/api/feedback'

const content = ref('')
const contact = ref('')
const loading = ref(false)

async function onSubmit() {
  if (!content.value.trim()) {
    showToast('请输入反馈内容')
    return
  }

  if (content.value.length > 500) {
    showToast('反馈内容不超过500字')
    return
  }

  loading.value = true
  showLoadingToast({ message: '提交中...', forbidClick: true })

  try {
    await feedbackApi.create({
      content: content.value,
      contact: contact.value || undefined,
    })
    closeToast()
    showToast('感谢您的反馈！')
    content.value = ''
    contact.value = ''
  } catch (error) {
    closeToast()
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="feedback-page">
    <van-nav-bar title="意见反馈" />

    <div class="content">
      <div class="form-card">
        <h3>我们期待您的建议</h3>
        <p class="hint">您的反馈将帮助我们改进服务</p>

        <van-form @submit="onSubmit">
          <van-field
            v-model="content"
            type="textarea"
            placeholder="请描述您的问题或建议..."
            :maxlength="500"
            show-word-limit
            rows="5"
            :rules="[{ required: true, message: '请输入反馈内容' }]"
          />

          <van-field
            v-model="contact"
            label="联系方式"
            placeholder="选填，方便我们联系您"
          />

          <div class="btn-group">
            <van-button
              block
              type="primary"
              native-type="submit"
              :loading="loading"
              loading-text="提交中..."
            >
              提交反馈
            </van-button>
          </div>
        </van-form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.feedback-page {
  min-height: 100vh;
  background: var(--bg-primary);
}

.content {
  padding: 20px;
}

.form-card {
  background: var(--bg-card);
  border-radius: var(--radius-lg);
  padding: 24px 16px;
  box-shadow: var(--shadow-md);
}

.form-card h3 {
  font-size: 20px;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 8px;
}

.hint {
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 20px;
}

.btn-group {
  margin-top: 24px;
}
</style>
