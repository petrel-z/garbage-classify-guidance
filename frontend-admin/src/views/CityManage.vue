<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete } from '@element-plus/icons-vue'
import request from '@/api/request'

interface City {
  id: number
  name: string
  code: string
  enabled: boolean
  sort_order: number
}

const cities = ref<City[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const dialogTitle = ref('新增城市')
const isEdit = ref(false)

const form = ref({
  id: 0,
  name: '',
  code: '',
})

const rules = {
  name: [{ required: true, message: '请输入城市名称', trigger: 'blur' }],
  code: [
    { required: true, message: '请输入城市代码', trigger: 'blur' },
    { pattern: /^[a-z]{2,16}$/, message: '代码为 2-16 位小写字母', trigger: 'blur' },
  ],
}

const formRef = ref()

const fetchCities = async () => {
  loading.value = true
  try {
    const res: any = await request.get('/cities')
    cities.value = res.data
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const handleAdd = () => {
  isEdit.value = false
  dialogTitle.value = '新增城市'
  form.value = { id: 0, name: '', code: '' }
  dialogVisible.value = true
}

const handleEdit = (row: City) => {
  isEdit.value = true
  dialogTitle.value = '编辑城市'
  form.value = { id: row.id, name: row.name, code: row.code }
  dialogVisible.value = true
}

const handleSubmit = async () => {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }

  try {
    if (isEdit.value) {
      await request.put(`/cities/${form.value.id}`, form.value)
      ElMessage.success('更新成功')
    } else {
      await request.post('/cities', form.value)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchCities()
  } catch (error) {
    // 错误已在拦截器中处理
  }
}

const handleDelete = async (row: City) => {
  try {
    await ElMessageBox.confirm(`确定删除城市"${row.name}"？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await request.delete(`/cities/${row.id}`)
    ElMessage.success('删除成功')
    fetchCities()
  } catch (error) {
    if (error !== 'cancel') {
      // 错误已在拦截器中处理
    }
  }
}

onMounted(() => {
  fetchCities()
})
</script>

<template>
  <div class="city-manage">
    <div class="header">
      <h2>城市管理</h2>
      <el-button type="primary" :icon="Plus" @click="handleAdd">
        新增城市
      </el-button>
    </div>

    <el-table :data="cities" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="name" label="城市名称" />
      <el-table-column prop="code" label="城市代码" />
      <el-table-column prop="sort_order" label="排序" width="80" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.enabled ? 'success' : 'danger'">
            {{ row.enabled ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" :icon="Edit" link @click="handleEdit(row)">
            编辑
          </el-button>
          <el-button type="danger" :icon="Delete" link @click="handleDelete(row)">
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="500px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
      >
        <el-form-item label="城市名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入城市名称" />
        </el-form-item>
        <el-form-item label="城市代码" prop="code">
          <el-input
            v-model="form.code"
            placeholder="请输入城市代码（如 sh）"
            :disabled="isEdit"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.city-manage {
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
</style>
