<script setup>
// 预约列表：分页筛选 + 改期 / 取消 / 到店 / 完成扣款
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import {
  arriveAppointment, cancelAppointment, completeAppointment, listAppointments,
  listMembers, listServiceItems, listTechnicians, listWorkstations,
  rescheduleAppointment,
} from '@/api'

const statusOptions = [
  { value: 'BOOKED', label: '已预约' },
  { value: 'RESCHEDULED', label: '已改期' },
  { value: 'ARRIVED', label: '已到店' },
  { value: 'SERVING', label: '服务中' },
  { value: 'COMPLETED', label: '已完成' },
  { value: 'CANCELLED', label: '已取消' },
  { value: 'NO_SHOW', label: '爽约' },
]
const statusTag = {
  BOOKED: 'primary', RESCHEDULED: 'warning', ARRIVED: 'warning',
  SERVING: 'success', COMPLETED: 'info', CANCELLED: 'info', NO_SHOW: 'danger',
}
const statusText = Object.fromEntries(statusOptions.map((s) => [s.value, s.label]))

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const dateRange = ref(null)
const query = reactive({ page: 1, size: 10, technician_id: null, member_id: null, status: null })

// 名称映射（列表接口只返回 id，前端拉一次字典表做展示）
const techMap = ref({})
const memberMap = ref({})
const wsMap = ref({})
const serviceMap = ref({})
const techOptions = ref([])
const memberOptions = ref([])
const memberSearching = ref(false)

async function fetchDictionaries() {
  const [techs, members, workstations, services] = await Promise.all([
    listTechnicians({ size: 100 }),
    listMembers({ size: 100 }),
    listWorkstations({ size: 100 }),
    listServiceItems({ size: 100 }),
  ])
  techOptions.value = techs.items
  techMap.value = Object.fromEntries(techs.items.map((t) => [t.id, t.name]))
  memberMap.value = Object.fromEntries(members.items.map((m) => [m.id, m.name]))
  wsMap.value = Object.fromEntries(workstations.items.map((w) => [w.id, w.name]))
  serviceMap.value = Object.fromEntries(services.items.map((s) => [s.id, s.name]))
}

// 会员远程搜索（用于筛选）
async function searchMember(keyword) {
  if (!keyword) return
  memberSearching.value = true
  try {
    const data = await listMembers({ keyword, size: 20 })
    memberOptions.value = data.items
  } finally {
    memberSearching.value = false
  }
}

function buildParams() {
  const params = {
    page: query.page, size: query.size,
    technician_id: query.technician_id || undefined,
    member_id: query.member_id || undefined,
    status: query.status || undefined,
  }
  if (dateRange.value?.length === 2) {
    params.date_from = dayjs(dateRange.value[0]).startOf('day').format('YYYY-MM-DD HH:mm:ss')
    // 后端 date_to 为不含边界，取次日起点才能包含当天全部预约
    params.date_to = dayjs(dateRange.value[1]).add(1, 'day').startOf('day').format('YYYY-MM-DD HH:mm:ss')
  }
  return params
}

async function fetchData() {
  loading.value = true
  try {
    const data = await listAppointments(buildParams())
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  query.page = 1
  fetchData()
}

function formatTime(t) {
  return dayjs(t).format('MM-DD HH:mm')
}

onMounted(async () => {
  await fetchDictionaries()
  await fetchData()
})

// ===== 操作 =====
async function handleArrive(row) {
  await arriveAppointment(row.id)
  ElMessage.success('已登记到店')
  fetchData()
}

async function handleCancel(row) {
  await ElMessageBox.confirm(`确定取消预约 #${row.id} 吗？`, '提示', { type: 'warning' })
  await cancelAppointment(row.id)
  ElMessage.success('取消成功')
  fetchData()
}

async function handleComplete(row) {
  await ElMessageBox.confirm('确认完成服务并按会员价×等级折扣扣款？', '核销确认', { type: 'warning' })
  const data = await completeAppointment(row.id)
  ElMessage.success(`扣款成功：¥${data.amount}，余额 ¥${data.balance_after}`)
  fetchData()
}

// 改期弹窗
const rescheduleVisible = ref(false)
const rescheduleTarget = ref(null)
const rescheduleFormRef = ref()
const rescheduleForm = reactive({ start_time: null })
const rescheduleRules = {
  start_time: [
    { required: true, message: '请选择新的开始时间', trigger: 'change' },
    {
      validator: (_rule, value, callback) => {
        if (value && dayjs(value).isBefore(dayjs())) {
          callback(new Error('预约时间不能早于当前时间'))
        } else {
          callback()
        }
      },
      trigger: 'change',
    },
  ],
}

function openReschedule(row) {
  rescheduleTarget.value = row
  rescheduleForm.start_time = null
  rescheduleVisible.value = true
}

async function submitReschedule() {
  await rescheduleFormRef.value.validate()
  const start = dayjs(rescheduleForm.start_time).format('YYYY-MM-DD HH:mm:ss')
  await rescheduleAppointment(rescheduleTarget.value.id, { start_time: start })
  ElMessage.success('改期成功')
  rescheduleVisible.value = false
  fetchData()
}
</script>

<template>
  <div>
    <!-- 筛选栏 -->
    <el-card>
      <el-space wrap>
        <el-date-picker v-model="dateRange" type="daterange" value-format="YYYY-MM-DD"
          start-placeholder="开始日期" end-placeholder="结束日期" style="width: 240px" />
        <el-select v-model="query.technician_id" clearable placeholder="发型师" style="width: 140px">
          <el-option v-for="t in techOptions" :key="t.id" :label="t.name" :value="t.id" />
        </el-select>
        <el-select v-model="query.member_id" clearable filterable remote :remote-method="searchMember"
          :loading="memberSearching" placeholder="输入姓名/手机号搜索会员" style="width: 210px">
          <el-option v-for="m in memberOptions" :key="m.id" :label="`${m.name}（${m.phone}）`" :value="m.id" />
        </el-select>
        <el-select v-model="query.status" clearable placeholder="状态" style="width: 130px">
          <el-option v-for="s in statusOptions" :key="s.value" :label="s.label" :value="s.value" />
        </el-select>
        <el-button type="primary" @click="search">查询</el-button>
        <el-button @click="() => { dateRange = null; Object.assign(query, { technician_id: null, member_id: null, status: null }); search() }">
          重置
        </el-button>
        <el-button type="success" @click="$router.push('/appointments/calendar')">去日历新增预约</el-button>
      </el-space>
    </el-card>

    <!-- 列表 -->
    <el-card style="margin-top: 12px">
      <el-table v-loading="loading" :data="rows" border>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column label="会员" width="120">
          <template #default="{ row }">{{ memberMap[row.member_id] || `#${row.member_id}` }}</template>
        </el-table-column>
        <el-table-column label="服务项目" min-width="140">
          <template #default="{ row }">{{ serviceMap[row.service_item_id] || `#${row.service_item_id}` }}</template>
        </el-table-column>
        <el-table-column label="发型师" width="110">
          <template #default="{ row }">{{ techMap[row.technician_id] || `#${row.technician_id}` }}</template>
        </el-table-column>
        <el-table-column label="工位" width="80">
          <template #default="{ row }">{{ wsMap[row.workstation_id] || `#${row.workstation_id}` }}</template>
        </el-table-column>
        <el-table-column label="时段" width="150">
          <template #default="{ row }">{{ formatTime(row.start_time) }} ~ {{ formatTime(row.end_time) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTag[row.status]">{{ statusText[row.status] }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <template v-if="['BOOKED', 'RESCHEDULED'].includes(row.status)">
              <el-button size="small" type="primary" @click="handleArrive(row)">到店</el-button>
              <el-button size="small" @click="openReschedule(row)">改期</el-button>
              <el-button size="small" type="danger" @click="handleCancel(row)">取消</el-button>
            </template>
            <el-button v-if="['ARRIVED', 'SERVING'].includes(row.status)" size="small" type="success"
              @click="handleComplete(row)">完成扣款</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination style="margin-top: 12px; justify-content: flex-end" background
        layout="total, prev, pager, next" :total="total" :page-size="query.size"
        :current-page="query.page" @current-change="(p) => { query.page = p; fetchData() }" />
    </el-card>

    <!-- 改期弹窗 -->
    <el-dialog v-model="rescheduleVisible" title="预约改期" width="420px">
      <p style="margin-top: 0; color: #606266">
        预约 #{{ rescheduleTarget?.id }}，当前时段：
        {{ rescheduleTarget ? formatTime(rescheduleTarget.start_time) + ' ~ ' + formatTime(rescheduleTarget.end_time) : '' }}
      </p>
      <el-form ref="rescheduleFormRef" :model="rescheduleForm" :rules="rescheduleRules">
        <el-form-item label="新开始时间" prop="start_time">
          <el-date-picker v-model="rescheduleForm.start_time" type="datetime"
            format="YYYY-MM-DD HH:mm" value-format="YYYY-MM-DD HH:mm:ss"
            :disabled-date="(d) => d.getTime() < dayjs().startOf('day').valueOf()"
            placeholder="选择时间" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rescheduleVisible = false">取消</el-button>
        <el-button type="primary" @click="submitReschedule">确认改期</el-button>
      </template>
    </el-dialog>
  </div>
</template>
