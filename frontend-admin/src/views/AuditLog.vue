<script setup lang="ts">
import { ref, onMounted } from 'vue'
import request from '@/api/request'

interface AuditLog {
  id: number
  admin_id: number
  action: string
  target_type: string
  target_id: number
  created_at: string
}

const logs = ref<AuditLog[]>([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

const getActionType = (action: string) => {
  const map: Record<string, string> = {
    create: 'success',
    update: 'warning',
    delete: 'danger',
    verify: 'success',
    reject: 'danger',
    reply: 'info',
    add_alias: 'info',
  }
  return map[action] || 'info'
}

const getActionLabel = (action: string) => {
  const map: Record<string, string> = {
    create: '创建',
    update: '更新',
    delete: '删除',
    verify: '审核通过',
    reject: '审核驳回',
    reply: '回复',
    add_alias: '添加别名',
  }
  return map[action] || action
}

const getTargetLabel = (targetType: string) => {
  const map: Record<string, string> = {
    city: '城市',
    category: '分类',
    item: '条目',
    feedback: '反馈',
  }
  return map[targetType] || targetType
}

const fetchLogs = async () => {
  loading.value = true
  try {
    const res: any = await request.get('/audit-logs', {
      params: {
        page: currentPage.value,
        page_size: pageSize.value,
      },
    })
    logs.value = res.data.items
    total.value = res.data.total
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  fetchLogs()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  fetchLogs()
}

onMounted(() => {
  fetchLogs()
})
</script>

<template>
  <div class="audit-log">
    <div class="header">
      <h2>审计日志</h2>
    </div>

    <!-- 表格 -->
    <el-table :data="logs" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="admin_id" label="管理员ID" width="100" />
      <el-table-column label="操作类型" width="120">
        <template #default="{ row }">
          <el-tag :type="getActionType(row.action)">
            {{ getActionLabel(row.action) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作对象" width="100">
        <template #default="{ row }">
          {{ getTargetLabel(row.target_type) }}
        </template>
      </el-table-column>
      <el-table-column prop="target_id" label="对象ID" width="100" />
      <el-table-column prop="created_at" label="操作时间" min-width="180" />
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
  </div>
</template>

<style scoped>
.audit-log {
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

.pagination {
  margin-top: 20px;
  justify-content: flex-end;
}
</style>
