<script setup>
// 服务项目管理：按分类筛选展示、新增/编辑
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createServiceItem, deleteServiceItem, listServiceItems, updateServiceItem,
} from '@/api'

const categories = ['剪发', '烫发', '染发', '护理', '洗吹']
const loading = ref(false)
const rows = ref([])
const total = ref(0)
const query = reactive({ category: '', page: 1, size: 10 })

async function fetchData() {
  loading.value = true
  try {
    const data = await listServiceItems({ ...query, category: query.category || undefined })
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function switchCategory(cat) {
  query.category = cat
  query.page = 1
  fetchData()
}

onMounted(fetchData)

// ===== 新增 / 编辑弹窗 =====
const dialogVisible = ref(false)
const dialogTitle = ref('新增项目')
const formRef = ref()
const editingId = ref(null)
const form = reactive({
  name: '', category: '剪发', duration_minutes: 60, price: null, member_price: null, status: 'ON',
})

const rules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  price: [{ required: true, message: '请输入标准价', trigger: 'blur' }],
  member_price: [{ required: true, message: '请输入会员价', trigger: 'blur' }],
}

function openCreate() {
  editingId.value = null
  dialogTitle.value = '新增项目'
  Object.assign(form, { name: '', category: '剪发', duration_minutes: 60, price: null, member_price: null, status: 'ON' })
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  dialogTitle.value = '编辑项目'
  Object.assign(form, {
    name: row.name, category: row.category, duration_minutes: row.duration_minutes,
    price: Number(row.price), member_price: Number(row.member_price), status: row.status,
  })
  dialogVisible.value = true
}

async function submitForm() {
  await formRef.value.validate()
  if (editingId.value) {
    await updateServiceItem(editingId.value, { ...form })
    ElMessage.success('更新成功')
  } else {
    await createServiceItem({ ...form })
    ElMessage.success('创建成功')
  }
  dialogVisible.value = false
  fetchData()
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除项目「${row.name}」吗？`, '警告', { type: 'warning' })
  await deleteServiceItem(row.id)
  ElMessage.success('删除成功')
  fetchData()
}
</script>

<template>
  <div>
    <!-- 分类切换 -->
    <el-card>
      <el-space>
        <el-radio-group :model-value="query.category" @change="switchCategory">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button v-for="c in categories" :key="c" :value="c">{{ c }}</el-radio-button>
        </el-radio-group>
        <el-button type="success" @click="openCreate">新增项目</el-button>
      </el-space>
    </el-card>

    <!-- 列表 -->
    <el-card style="margin-top: 12px">
      <el-table v-loading="loading" :data="rows" border>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="name" label="项目名称" min-width="160" />
        <el-table-column prop="category" label="分类" width="90">
          <template #default="{ row }"><el-tag>{{ row.category }}</el-tag></template>
        </el-table-column>
        <el-table-column label="时长" width="100">
          <template #default="{ row }">{{ row.duration_minutes }} 分钟</template>
        </el-table-column>
        <el-table-column label="标准价" width="100">
          <template #default="{ row }">¥{{ row.price }}</template>
        </el-table-column>
        <el-table-column label="会员价" width="100">
          <template #default="{ row }">
            <span style="color: #e6a23c; font-weight: 600">¥{{ row.member_price }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'ON' ? 'success' : 'info'">
              {{ row.status === 'ON' ? '上架' : '下架' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination style="margin-top: 12px; justify-content: flex-end" background
        layout="total, prev, pager, next" :total="total" :page-size="query.size"
        :current-page="query.page" @current-change="(p) => { query.page = p; fetchData() }" />
    </el-card>

    <!-- 新增 / 编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" style="width: 100%">
            <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
          </el-select>
        </el-form-item>
        <el-form-item label="时长(分钟)">
          <el-input-number v-model="form.duration_minutes" :min="15" :step="15" style="width: 100%" />
        </el-form-item>
        <el-form-item label="标准价" prop="price">
          <el-input-number v-model="form.price" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="会员价" prop="member_price">
          <el-input-number v-model="form.member_price" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" active-value="ON" inactive-value="OFF"
            active-text="上架" inactive-text="下架" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
