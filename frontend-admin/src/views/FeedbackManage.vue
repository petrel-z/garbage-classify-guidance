<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ChatDotRound } from '@element-plus/icons-vue'
import request from '@/api/request'

interface Feedback {
  id: number
  user_id: number
  content: string
  status: string
  contact: string
  reply: string
  created_at: string
}

const feedbacks = ref<Feedback[]>([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 筛选条件
const statusFilter = ref('')

// 对话框
const detailVisible = ref(false)
const replyVisible = ref(false)
const currentFeedback = ref<Feedback | null>(null)
const replyContent = ref('')

const statusOptions = [
  { value: '', label: '全部' },
  { value: 'pending', label: '未处理' },
  { value: 'processing', label: '处理中' },
  { value: 'resolved', label: '已处理' },
]

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    pending: 'danger',
    processing: 'warning',
    resolved: 'success',
  }
  return map[status] || 'info'
}

const getStatusLabel = (status: string) => {
  const opt = statusOptions.find((o) => o.value === status)
  return opt ? opt.label : status
}

const fetchFeedbacks = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (statusFilter.value) params.status = statusFilter.value

    const res: any = await request.get('/feedbacks', { params })
    feedbacks.value = res.data.items
    total.value = res.data.total
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  currentPage.value = 1
  fetchFeedbacks()
}

const handleViewDetail = (row: Feedback) => {
  currentFeedback.value = row
  detailVisible.value = true
}

const handleOpenReply = (row: Feedback) => {
  currentFeedback.value = row
  replyContent.value = row.reply || ''
  replyVisible.value = true
}

const handleSubmitReply = async () => {
  if (!replyContent.value.trim()) {
    ElMessage.warning('请输入回复内容')
    return
  }

  try {
    await request.post(`/feedbacks/${currentFeedback.value?.id}/reply`, {
      reply: replyContent.value,
    })
    ElMessage.success('回复成功')
    replyVisible.value = false
    fetchFeedbacks()
  } catch (error) {
    // 错误已在拦截器中处理
  }
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  fetchFeedbacks()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  fetchFeedbacks()
}

onMounted(() => {
  fetchFeedbacks()
})
</script>

<template>
  <div class="feedback-manage">
    <div class="header">
      <h2>反馈管理</h2>
    </div>

    <!-- 筛选栏 -->
    <el-form :inline="true" class="filter-form">
      <el-form-item label="状态">
        <el-select v-model="statusFilter" placeholder="全部状态" clearable @change="handleSearch">
          <el-option
            v-for="opt in statusOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>
      </el-form-item>
    </el-form>

    <!-- 表格 -->
    <el-table :data="feedbacks" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="user_id" label="用户ID" width="100" />
      <el-table-column prop="content" label="反馈内容" min-width="200" show-overflow-tooltip />
      <el-table-column prop="contact" label="联系方式" width="150" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">
            {{ getStatusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="提交时间" width="180" />
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="handleViewDetail(row)">
            查看
          </el-button>
          <el-button type="success" :icon="ChatDotRound" link @click="handleOpenReply(row)">
            回复
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <el-pagination
      class="pagination"
      :current-page="currentPage"
      :page-size="pageSize"
      :page-sizes="[10, 20, 50, 100]"
      :total="total"
      layout="total, sizes, prev, pager, next, jumper"
      @current-change="handlePageChange"
      @size-change="handleSizeChange"
    />

    <!-- 详情对话框 -->
    <el-dialog v-model="detailVisible" title="反馈详情" width="500px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="ID">{{ currentFeedback?.id }}</el-descriptions-item>
        <el-descriptions-item label="用户ID">{{ currentFeedback?.user_id }}</el-descriptions-item>
        <el-descriptions-item label="反馈内容">{{ currentFeedback?.content }}</el-descriptions-item>
        <el-descriptions-item label="联系方式">{{ currentFeedback?.contact || '未填写' }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(currentFeedback?.status || '')">
            {{ getStatusLabel(currentFeedback?.status || '') }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="提交时间">{{ currentFeedback?.created_at }}</el-descriptions-item>
        <el-descriptions-item label="管理员回复">
          {{ currentFeedback?.reply || '暂无回复' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <!-- 回复对话框 -->
    <el-dialog v-model="replyVisible" title="回复反馈" width="500px">
      <el-form label-width="80px">
        <el-form-item label="反馈内容">
          <el-input
            :model-value="currentFeedback?.content"
            type="textarea"
            :rows="3"
            disabled
          />
        </el-form-item>
        <el-form-item label="回复内容">
          <el-input
            v-model="replyContent"
            type="textarea"
            :rows="4"
            placeholder="请输入回复内容"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="replyVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmitReply">提交回复</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.feedback-manage {
  background-color: #fff;
  padding: 20px;
  border-radius: 4px;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.header h2 {
  margin: 0;
  color: #303133;
}

.filter-form {
  margin-bottom: 20px;
  padding: 16px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.pagination {
  margin-top: 20px;
  justify-content: flex-end;
}
</style>
