<script setup>
// 发型师管理：列表 + 排班设置
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createSchedule, createTechnician, deleteSchedule, deleteTechnician,
  listSchedules, listTechnicians, updateTechnician,
} from '@/api'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const query = reactive({ keyword: '', page: 1, size: 10 })

async function fetchData() {
  loading.value = true
  try {
    const data = await listTechnicians(query)
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

onMounted(fetchData)

const levelText = { '总监': '总监', '首席': '首席', '高级': '高级', '助理': '助理' }
const levelTag = { '总监': 'danger', '首席': 'warning', '高级': 'success', '助理': 'info' }

// ===== 新增 / 编辑弹窗 =====
const dialogVisible = ref(false)
const dialogTitle = ref('新增发型师')
const formRef = ref()
const editingId = ref(null)
const form = reactive({ name: '', phone: '', level: '高级', status: 'ACTIVE' })

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1\d{10}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
}

function openCreate() {
  editingId.value = null
  dialogTitle.value = '新增发型师'
  Object.assign(form, { name: '', phone: '', level: '高级', status: 'ACTIVE' })
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  dialogTitle.value = '编辑发型师'
  Object.assign(form, { name: row.name, phone: row.phone, level: row.level, status: row.status })
  dialogVisible.value = true
}

async function submitForm() {
  await formRef.value.validate()
  if (editingId.value) {
    await updateTechnician(editingId.value, { ...form })
    ElMessage.success('更新成功')
  } else {
    await createTechnician({ ...form })
    ElMessage.success('创建成功')
  }
  dialogVisible.value = false
  fetchData()
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除发型师「${row.name}」吗？`, '警告', { type: 'warning' })
  await deleteTechnician(row.id)
  ElMessage.success('删除成功')
  fetchData()
}

// ===== 排班弹窗 =====
const scheduleVisible = ref(false)
const scheduleTech = ref(null)
const schedules = ref([])
const scheduleFormRef = ref()
const scheduleForm = reactive({ work_date: '', start_time: '10:00', end_time: '21:00', status: 'WORKING' })

async function openSchedules(row) {
  scheduleTech.value = row
  Object.assign(scheduleForm, { work_date: '', start_time: '10:00', end_time: '21:00', status: 'WORKING' })
  scheduleVisible.value = true
  await loadSchedules()
}

async function loadSchedules() {
  schedules.value = await listSchedules(scheduleTech.value.id)
}

async function addSchedule() {
  if (!scheduleForm.work_date) {
    ElMessage.warning('请选择排班日期')
    return
  }
  if (scheduleForm.end_time <= scheduleForm.start_time) {
    ElMessage.warning('下班时间必须晚于上班时间')
    return
  }
  await createSchedule(scheduleTech.value.id, {
    ...scheduleForm,
    // 后端 time 字段接受 HH:mm:ss
    start_time: `${scheduleForm.start_time}:00`,
    end_time: `${scheduleForm.end_time}:00`,
  })
  ElMessage.success('排班添加成功')
  await loadSchedules()
}

async function removeSchedule(row) {
  await ElMessageBox.confirm('确定删除该排班吗？', '提示', { type: 'warning' })
  await deleteSchedule(scheduleTech.value.id, row.id)
  ElMessage.success('删除成功')
  await loadSchedules()
}
</script>

<template>
  <div>
    <el-card>
      <el-space>
        <el-input v-model="query.keyword" placeholder="姓名 / 手机号" clearable style="width: 220px"
          @keyup.enter="() => { query.page = 1; fetchData() }" />
        <el-button type="primary" @click="() => { query.page = 1; fetchData() }">搜索</el-button>
        <el-button type="success" @click="openCreate">新增发型师</el-button>
      </el-space>
    </el-card>

    <el-card style="margin-top: 12px">
      <el-table v-loading="loading" :data="rows" border>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="name" label="姓名" width="120" />
        <el-table-column prop="phone" label="手机号" width="140" />
        <el-table-column label="职称" width="100">
          <template #default="{ row }">
            <el-tag :type="levelTag[row.level]">{{ levelText[row.level] || row.level }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'ACTIVE' ? 'success' : 'info'">
              {{ row.status === 'ACTIVE' ? '在职' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="primary" @click="openSchedules(row)">排班设置</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination style="margin-top: 12px; justify-content: flex-end" background
        layout="total, prev, pager, next" :total="total" :page-size="query.size"
        :current-page="query.page" @current-change="(p) => { query.page = p; fetchData() }" />
    </el-card>

    <!-- 新增 / 编辑 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="440px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="姓名" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="手机号" prop="phone"><el-input v-model="form.phone" maxlength="11" /></el-form-item>
        <el-form-item label="职称">
          <el-select v-model="form.level" style="width: 100%">
            <el-option v-for="l in ['总监', '首席', '高级', '助理']" :key="l" :label="l" :value="l" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.status" active-value="ACTIVE" inactive-value="INACTIVE"
            active-text="在职" inactive-text="停用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <!-- 排班设置 -->
    <el-dialog v-model="scheduleVisible" :title="`${scheduleTech?.name} 的排班`" width="720px">
      <el-form :inline="true">
        <el-form-item label="日期">
          <el-date-picker v-model="scheduleForm.work_date" type="date" value-format="YYYY-MM-DD"
            placeholder="选择日期" style="width: 150px" />
        </el-form-item>
        <el-form-item label="上班">
          <el-time-select v-model="scheduleForm.start_time" start="08:00" step="00:30" end="21:00"
            placeholder="上班时间" style="width: 120px" />
        </el-form-item>
        <el-form-item label="下班">
          <el-time-select v-model="scheduleForm.end_time" start="08:30" step="00:30" end="23:00"
            placeholder="下班时间" style="width: 120px" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="scheduleForm.status" style="width: 100px">
            <el-option label="上班" value="WORKING" />
            <el-option label="休息" value="OFF" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="addSchedule">添加排班</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="schedules" border max-height="360">
        <el-table-column prop="work_date" label="日期" width="120" />
        <el-table-column prop="start_time" label="上班时间" width="110" />
        <el-table-column prop="end_time" label="下班时间" width="110" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'WORKING' ? 'success' : 'info'">
              {{ row.status === 'WORKING' ? '上班' : '休息' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90">
          <template #default="{ row }">
            <el-button size="small" type="danger" @click="removeSchedule(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>
