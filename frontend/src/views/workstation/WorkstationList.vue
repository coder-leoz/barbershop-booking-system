<script setup>
// 工位管理：列表、新增、编辑、删除
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createWorkstation, deleteWorkstation, listWorkstations, updateWorkstation,
} from '@/api'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const query = reactive({ page: 1, size: 10 })

async function fetchData() {
  loading.value = true
  try {
    const data = await listWorkstations(query)
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

onMounted(fetchData)

const dialogVisible = ref(false)
const dialogTitle = ref('新增工位')
const formRef = ref()
const editingId = ref(null)
const form = reactive({ name: '', status: 'ACTIVE' })
const rules = {
  name: [{ required: true, message: '请输入工位编号（如 A1）', trigger: 'blur' }],
}

function openCreate() {
  editingId.value = null
  dialogTitle.value = '新增工位'
  Object.assign(form, { name: '', status: 'ACTIVE' })
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  dialogTitle.value = '编辑工位'
  Object.assign(form, { name: row.name, status: row.status })
  dialogVisible.value = true
}

async function submitForm() {
  await formRef.value.validate()
  if (editingId.value) {
    await updateWorkstation(editingId.value, { ...form })
    ElMessage.success('更新成功')
  } else {
    await createWorkstation({ ...form })
    ElMessage.success('创建成功')
  }
  dialogVisible.value = false
  fetchData()
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除工位「${row.name}」吗？`, '警告', { type: 'warning' })
  await deleteWorkstation(row.id)
  ElMessage.success('删除成功')
  fetchData()
}
</script>

<template>
  <div>
    <el-card>
      <el-button type="success" @click="openCreate">新增工位</el-button>
    </el-card>

    <el-card style="margin-top: 12px">
      <el-table v-loading="loading" :data="rows" border>
        <el-table-column prop="id" label="ID" width="90" />
        <el-table-column prop="name" label="工位编号" width="160" />
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="row.status === 'ACTIVE' ? 'success' : 'info'">
              {{ row.status === 'ACTIVE' ? '可用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160">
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

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="400px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="工位编号" prop="name">
          <el-input v-model="form.name" placeholder="如 A1、B2" />
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" active-value="ACTIVE" inactive-value="INACTIVE"
            active-text="可用" inactive-text="停用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>
