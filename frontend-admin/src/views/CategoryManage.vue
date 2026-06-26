<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete } from '@element-plus/icons-vue'
import request from '@/api/request'

interface Category {
  id: number
  city_id: number
  name: string
  code: string
  color: string
  sort_order: number
}

interface City {
  id: number
  name: string
  code: string
}

const categories = ref<Category[]>([])
const cities = ref<City[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const dialogTitle = ref('新增分类')
const isEdit = ref(false)

const form = ref({
  id: 0,
  city_id: 0,
  name: '',
  code: '',
  color: '#409eff',
  sort_order: 0,
})

const rules = {
  city_id: [{ required: true, message: '请选择城市', trigger: 'change' }],
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
  code: [{ required: true, message: '请选择分类代码', trigger: 'change' }],
  color: [{ required: true, message: '请选择颜色', trigger: 'change' }],
}

const formRef = ref()

const categoryOptions = [
  { value: 'recyclable', label: '可回收物' },
  { value: 'hazardous', label: '有害垃圾' },
  { value: 'wet', label: '湿垃圾（厨余）' },
  { value: 'dry', label: '干垃圾（其他）' },
]

const fetchCategories = async () => {
  loading.value = true
  try {
    const res: any = await request.get('/categories')
    categories.value = res.data
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const fetchCities = async () => {
  try {
    const res: any = await request.get('/cities')
    cities.value = res.data
  } catch (error) {
    // 错误已在拦截器中处理
  }
}

const getCityName = (cityId: number) => {
  const city = cities.value.find((c) => c.id === cityId)
  return city ? city.name : '未知'
}

const getCategoryLabel = (code: string) => {
  const opt = categoryOptions.find((o) => o.value === code)
  return opt ? opt.label : code
}

const handleAdd = () => {
  isEdit.value = false
  dialogTitle.value = '新增分类'
  form.value = { id: 0, city_id: 0, name: '', code: '', color: '#409eff', sort_order: 0 }
  dialogVisible.value = true
}

const handleEdit = (row: Category) => {
  isEdit.value = true
  dialogTitle.value = '编辑分类'
  form.value = { ...row }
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
      await request.put(`/categories/${form.value.id}`, form.value)
      ElMessage.success('更新成功')
    } else {
      await request.post('/categories', form.value)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchCategories()
  } catch (error) {
    // 错误已在拦截器中处理
  }
}

const handleDelete = async (row: Category) => {
  try {
    await ElMessageBox.confirm(`确定删除分类"${row.name}"？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await request.delete(`/categories/${row.id}`)
    ElMessage.success('删除成功')
    fetchCategories()
  } catch (error) {
    if (error !== 'cancel') {
      // 错误已在拦截器中处理
    }
  }
}

onMounted(() => {
  fetchCities()
  fetchCategories()
})
</script>

<template>
  <div class="category-manage">
    <div class="header">
      <h2>分类管理</h2>
      <el-button type="primary" :icon="Plus" @click="handleAdd">
        新增分类
      </el-button>
    </div>

    <el-table :data="categories" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column label="城市" width="120">
        <template #default="{ row }">
          {{ getCityName(row.city_id) }}
        </template>
      </el-table-column>
      <el-table-column prop="name" label="分类名称" />
      <el-table-column label="分类代码" width="150">
        <template #default="{ row }">
          <el-tag>{{ getCategoryLabel(row.code) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="颜色" width="100">
        <template #default="{ row }">
          <div
            class="color-block"
            :style="{ backgroundColor: row.color }"
          />
        </template>
      </el-table-column>
      <el-table-column prop="sort_order" label="排序" width="80" />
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
        <el-form-item label="所属城市" prop="city_id">
          <el-select v-model="form.city_id" placeholder="请选择城市" :disabled="isEdit">
            <el-option
              v-for="city in cities"
              :key="city.id"
              :label="city.name"
              :value="city.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="分类代码" prop="code">
          <el-select v-model="form.code" placeholder="请选择分类代码" :disabled="isEdit">
            <el-option
              v-for="opt in categoryOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入分类名称" />
        </el-form-item>
        <el-form-item label="颜色" prop="color">
          <el-color-picker v-model="form.color" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" :max="999" />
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
.category-manage {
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

.color-block {
  width: 24px;
  height: 24px;
  border-radius: 4px;
  border: 1px solid #dcdfe6;
}
</style>
