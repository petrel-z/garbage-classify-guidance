<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete, Check, Close } from '@element-plus/icons-vue'
import request from '@/api/request'

interface Item {
  id: number
  canonical_name: string
  city_id: number
  category_id: number
  source: string
  verified: boolean
}

interface City {
  id: number
  name: string
}

interface Category {
  id: number
  city_id: number
  name: string
  code: string
}

const items = ref<Item[]>([])
const cities = ref<City[]>([])
const categories = ref<Category[]>([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 筛选条件
const filters = ref({
  city_id: undefined as number | undefined,
  category_id: undefined as number | undefined,
  keyword: '',
  verified: undefined as boolean | undefined,
})

// 当前 tab
const activeTab = ref('all')

// 对话框
const dialogVisible = ref(false)
const dialogTitle = ref('新增条目')
const isEdit = ref(false)
const aliasInput = ref('')
const aliasList = ref<string[]>([])

const form = ref({
  id: 0,
  canonical_name: '',
  city_id: 0,
  category_id: 0,
  definition: '',
  processing_method: '',
  disposal_notes: '',
})

const rules = {
  canonical_name: [{ required: true, message: '请输入条目名称', trigger: 'blur' }],
  city_id: [{ required: true, message: '请选择城市', trigger: 'change' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  definition: [{ required: true, message: '请输入定义', trigger: 'blur' }],
  processing_method: [{ required: true, message: '请输入处理方式', trigger: 'blur' }],
}

const formRef = ref()

// 根据选中城市筛选分类
const filteredCategories = computed(() => {
  if (!form.value.city_id) return categories.value
  return categories.value.filter((c) => c.city_id === form.value.city_id)
})

const fetchItems = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (filters.value.city_id) params.city_id = filters.value.city_id
    if (filters.value.category_id) params.category_id = filters.value.category_id
    if (filters.value.keyword) params.keyword = filters.value.keyword
    if (filters.value.verified !== undefined) params.verified = filters.value.verified

    const res: any = await request.get('/items', { params })
    items.value = res.data.items
    total.value = res.data.total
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

const fetchCategories = async () => {
  try {
    const res: any = await request.get('/categories')
    categories.value = res.data
  } catch (error) {
    // 错误已在拦截器中处理
  }
}

const getCityName = (cityId: number) => {
  const city = cities.value.find((c) => c.id === cityId)
  return city ? city.name : '未知'
}

const getCategoryName = (categoryId: number) => {
  const cat = categories.value.find((c) => c.id === categoryId)
  return cat ? cat.name : '未知'
}

const handleTabChange = (tab: string) => {
  activeTab.value = tab
  if (tab === 'pending') {
    filters.value.verified = false
  } else {
    filters.value.verified = undefined
  }
  currentPage.value = 1
  fetchItems()
}

const handleSearch = () => {
  currentPage.value = 1
  fetchItems()
}

const handleReset = () => {
  filters.value = {
    city_id: undefined,
    category_id: undefined,
    keyword: '',
    verified: undefined,
  }
  currentPage.value = 1
  fetchItems()
}

const handleAdd = () => {
  isEdit.value = false
  dialogTitle.value = '新增条目'
  form.value = {
    id: 0,
    canonical_name: '',
    city_id: 0,
    category_id: 0,
    definition: '',
    processing_method: '',
    disposal_notes: '',
  }
  aliasList.value = []
  aliasInput.value = ''
  dialogVisible.value = true
}

const handleEdit = async (row: Item) => {
  isEdit.value = true
  dialogTitle.value = '编辑条目'

  // 先用列表数据填充基本信息
  form.value = {
    id: row.id,
    canonical_name: row.canonical_name,
    city_id: row.city_id,
    category_id: row.category_id,
    definition: '',
    processing_method: '',
    disposal_notes: '',
  }

  // 调用详情接口获取完整信息
  try {
    const res: any = await request.get(`/items/${row.id}`)
    const detail = res.data
    form.value = {
      id: detail.id,
      canonical_name: detail.canonical_name,
      city_id: detail.city_id,
      category_id: detail.category_id,
      definition: detail.definition || '',
      processing_method: detail.processing_method || '',
      disposal_notes: detail.disposal_notes || '',
    }
  } catch (error) {
    // 错误已在拦截器中处理
  }

  aliasList.value = []
  aliasInput.value = ''
  dialogVisible.value = true
}

const handleAddAlias = () => {
  const alias = aliasInput.value.trim()
  if (alias && !aliasList.value.includes(alias)) {
    aliasList.value.push(alias)
    aliasInput.value = ''
  }
}

const handleRemoveAlias = (index: number) => {
  aliasList.value.splice(index, 1)
}

const handleSubmit = async () => {
  try {
    await formRef.value?.validate()
  } catch {
    return
  }

  try {
    if (isEdit.value) {
      await request.put(`/items/${form.value.id}`, form.value)
      ElMessage.success('更新成功')
    } else {
      await request.post('/items', form.value)
      ElMessage.success('创建成功')
    }

    // 添加别名
    if (aliasList.value.length > 0) {
      const itemId = form.value.id || (await fetchLastItemId())
      for (const alias of aliasList.value) {
        await request.post(`/items/${itemId}/aliases`, { alias_name: alias })
      }
    }

    dialogVisible.value = false
    fetchItems()
  } catch (error) {
    // 错误已在拦截器中处理
  }
}

const fetchLastItemId = async () => {
  // 简化处理：重新获取列表取第一个
  const res: any = await request.get('/items', { params: { page: 1, page_size: 1 } })
  return res.data.items[0]?.id
}

const handleDelete = async (row: Item) => {
  try {
    await ElMessageBox.confirm(`确定删除条目"${row.canonical_name}"？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await request.delete(`/items/${row.id}`)
    ElMessage.success('删除成功')
    fetchItems()
  } catch (error) {
    if (error !== 'cancel') {
      // 错误已在拦截器中处理
    }
  }
}

const handleVerify = async (row: Item, verified: boolean) => {
  try {
    const action = verified ? '通过' : '驳回'
    await ElMessageBox.confirm(`确定${action}条目"${row.canonical_name}"？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await request.post(`/items/${row.id}/verify`, { verified })
    ElMessage.success(`${action}成功`)
    fetchItems()
  } catch (error) {
    if (error !== 'cancel') {
      // 错误已在拦截器中处理
    }
  }
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  fetchItems()
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  fetchItems()
}

onMounted(() => {
  fetchCities()
  fetchCategories()
  fetchItems()
})
</script>

<template>
  <div class="item-manage">
    <div class="header">
      <h2>条目管理</h2>
      <el-button type="primary" :icon="Plus" @click="handleAdd">
        新增条目
      </el-button>
    </div>

    <!-- Tab 切换 -->
    <el-tabs v-model="activeTab" @tab-change="handleTabChange">
      <el-tab-pane label="全部条目" name="all" />
      <el-tab-pane label="待审核" name="pending" />
    </el-tabs>

    <!-- 搜索栏 -->
    <el-form :inline="true" class="search-form">
      <el-form-item label="城市">
        <el-select v-model="filters.city_id" placeholder="全部城市" clearable style="width: 140px">
          <el-option
            v-for="city in cities"
            :key="city.id"
            :label="city.name"
            :value="city.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="分类">
        <el-select v-model="filters.category_id" placeholder="全部分类" clearable style="width: 140px">
          <el-option
            v-for="cat in categories"
            :key="cat.id"
            :label="cat.name"
            :value="cat.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="关键词">
        <el-input v-model="filters.keyword" placeholder="搜索条目名称" clearable />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleSearch">搜索</el-button>
        <el-button @click="handleReset">重置</el-button>
      </el-form-item>
    </el-form>

    <!-- 表格 -->
    <el-table :data="items" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="canonical_name" label="条目名称" min-width="120" />
      <el-table-column label="城市" width="100">
        <template #default="{ row }">
          {{ getCityName(row.city_id) }}
        </template>
      </el-table-column>
      <el-table-column label="分类" width="120">
        <template #default="{ row }">
          {{ getCategoryName(row.category_id) }}
        </template>
      </el-table-column>
      <el-table-column label="来源" width="80">
        <template #default="{ row }">
          <el-tag :type="row.source === 'llm' ? 'warning' : 'info'">
            {{ row.source === 'llm' ? 'AI' : '人工' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" min-width="120">
        <template #default="{ row }">
          <el-tag :type="row.verified ? 'success' : 'danger'">
            {{ row.verified ? '已审核' : '待审核' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" min-width="250" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" :icon="Edit" link @click="handleEdit(row)">
            编辑
          </el-button>
          <el-button
            v-if="!row.verified"
            type="success"
            :icon="Check"
            link
            @click="handleVerify(row, true)"
          >
            通过
          </el-button>
          <el-button
            v-if="!row.verified"
            type="warning"
            :icon="Close"
            link
            @click="handleVerify(row, false)"
          >
            驳回
          </el-button>
          <el-button type="danger" :icon="Delete" link @click="handleDelete(row)">
            删除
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

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="600px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
      >
        <el-form-item label="条目名称" prop="canonical_name">
          <el-input v-model="form.canonical_name" placeholder="请输入条目名称" />
        </el-form-item>
        <el-form-item label="所属城市" prop="city_id">
          <el-select v-model="form.city_id" placeholder="请选择城市">
            <el-option
              v-for="city in cities"
              :key="city.id"
              :label="city.name"
              :value="city.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="所属分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="请选择分类">
            <el-option
              v-for="cat in filteredCategories"
              :key="cat.id"
              :label="cat.name"
              :value="cat.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="定义" prop="definition">
          <el-input
            v-model="form.definition"
            type="textarea"
            :rows="3"
            placeholder="请输入定义"
          />
        </el-form-item>
        <el-form-item label="处理方式" prop="processing_method">
          <el-input
            v-model="form.processing_method"
            type="textarea"
            :rows="3"
            placeholder="请输入处理方式"
          />
        </el-form-item>
        <el-form-item label="投放禁忌">
          <el-input
            v-model="form.disposal_notes"
            type="textarea"
            :rows="2"
            placeholder="请输入投放禁忌（可选）"
          />
        </el-form-item>
        <el-form-item label="别名">
          <div class="alias-input">
            <el-input
              v-model="aliasInput"
              placeholder="输入别名后按回车"
              @keyup.enter="handleAddAlias"
            />
            <el-button @click="handleAddAlias">添加</el-button>
          </div>
          <div class="alias-list" v-if="aliasList.length > 0">
            <el-tag
              v-for="(alias, index) in aliasList"
              :key="index"
              closable
              @close="handleRemoveAlias(index)"
            >
              {{ alias }}
            </el-tag>
          </div>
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
.item-manage {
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

.search-form {
  margin-bottom: 20px;
  padding: 16px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.pagination {
  margin-top: 20px;
  justify-content: flex-end;
}

.alias-input {
  display: flex;
  gap: 8px;
}

.alias-list {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
