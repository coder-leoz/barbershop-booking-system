<script setup>
// 预约日历：横轴时间（30 分钟一档，10:00~21:00）、纵轴发型师，展示已占用时段
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import {
  createAppointment, getCalendar, listMembers, listServiceItems,
  listTechnicians, listWorkstations,
} from '@/api'

const statusTag = {
  BOOKED: 'primary', RESCHEDULED: 'warning', ARRIVED: 'warning',
  SERVING: 'success', COMPLETED: 'info', CANCELLED: 'info', NO_SHOW: 'danger',
}
const statusText = {
  BOOKED: '已预约', RESCHEDULED: '已改期', ARRIVED: '已到店',
  SERVING: '服务中', COMPLETED: '已完成', CANCELLED: '已取消', NO_SHOW: '爽约',
}

// 营业时间与时段粒度：10:00~21:00，30 分钟一档
const OPEN_HOUR = 10
const CLOSE_HOUR = 21
const SLOT_MINUTES = 30

const selectedDate = ref(dayjs().format('YYYY-MM-DD'))
const technicians = ref([])
const appointments = ref([])
const loading = ref(false)

// 时间轴：22 个半小时格
const slots = computed(() =>
  Array.from(
    { length: ((CLOSE_HOUR - OPEN_HOUR) * 60) / SLOT_MINUTES },
    (_, i) => dayjs(selectedDate.value).hour(OPEN_HOUR).minute(i * SLOT_MINUTES).second(0),
  ),
)

async function fetchData() {
  loading.value = true
  try {
    const data = await getCalendar(selectedDate.value)
    appointments.value = data.items
  } finally {
    loading.value = false
  }
}

function changeDate(d) {
  selectedDate.value = d
  fetchData()
}

onMounted(async () => {
  const techs = await listTechnicians({ size: 100 })
  technicians.value = techs.items
  await fetchData()
})

// 计算某发型师一行的格子：命中预约的格合并 colspan，展示预约信息
function rowCells(techId) {
  // 排除已取消/爽约的预约（不占用时段）
  const appts = appointments.value.filter(
    (a) => a.technician_id === techId && !['CANCELLED', 'NO_SHOW'].includes(a.status),
  )
  const cells = []
  let i = 0
  while (i < slots.value.length) {
    const slotStart = slots.value[i]
    const slotEnd = slotStart.add(SLOT_MINUTES, 'minute')
    const hit = appts.find(
      (a) => dayjs(a.start_time) < slotEnd && dayjs(a.end_time) > slotStart,
    )
    if (hit) {
      // 统计该预约连续覆盖的格子数（超出营业时间则截断显示）
      let span = 0
      while (i + span < slots.value.length) {
        const s = slots.value[i + span]
        const e = s.add(SLOT_MINUTES, 'minute')
        if (dayjs(hit.start_time) < e && dayjs(hit.end_time) > s) span++
        else break
      }
      cells.push({ type: 'appt', appt: hit, span })
      i += span
    } else {
      // 空格自带所属时段，方便点击时回填开始时间
      cells.push({ type: 'empty', span: 1, slot: slotStart })
      i++
    }
  }
  return cells
}

// 点击空白格：打开新增预约弹窗并预填开始时间
async function onCellClick(cell) {
  if (cell.type !== 'empty') return
  await openCreate()
  createDialogForm.start_time = cell.slot.format('YYYY-MM-DD HH:mm:ss')
}

// ===== 新增预约弹窗 =====
const dialogVisible = ref(false)
const formRef = ref()
const submitting = ref(false)
const memberOptions = ref([])
const memberSearching = ref(false)
const serviceOptions = ref([])
const workstationOptions = ref([])

const createDialogForm = reactive({
  member_id: null, service_item_id: null, technician_id: null,
  start_time: null, workstation_id: null, remark: '',
})

// 表单校验：必填 + 手机号（会员远程搜索无需格式校验）+ 时间不可早于当前
const rules = {
  member_id: [{ required: true, message: '请选择会员', trigger: 'change' }],
  service_item_id: [{ required: true, message: '请选择服务项目', trigger: 'change' }],
  technician_id: [{ required: true, message: '请选择发型师', trigger: 'change' }],
  start_time: [
    { required: true, message: '请选择开始时间', trigger: 'change' },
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
  workstation_id: [{ required: true, message: '请选择工位', trigger: 'change' }],
}

// 选中项目后自动带出时长与会员价
const selectedService = computed(() =>
  serviceOptions.value.find((s) => s.id === createDialogForm.service_item_id),
)

// 自动计算结束时间
const endTimeText = computed(() => {
  if (!createDialogForm.start_time || !selectedService.value) return ''
  return dayjs(createDialogForm.start_time)
    .add(selectedService.value.duration_minutes, 'minute')
    .format('YYYY-MM-DD HH:mm')
})

async function openCreate() {
  Object.assign(createDialogForm, {
    member_id: null, service_item_id: null, technician_id: null,
    start_time: null, workstation_id: null, remark: '',
  })
  // 加载下拉数据：上架项目、在职发型师的工位
  const [services, workstations] = await Promise.all([
    listServiceItems({ size: 100, status: 'ON' }),
    listWorkstations({ size: 100 }),
  ])
  serviceOptions.value = services.items
  workstationOptions.value = workstations.items.filter((w) => w.status === 'ACTIVE')
  dialogVisible.value = true
}

// 会员远程搜索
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

async function submitCreate() {
  await formRef.value.validate()
  submitting.value = true
  try {
    await createAppointment({
      member_id: createDialogForm.member_id,
      technician_id: createDialogForm.technician_id,
      workstation_id: createDialogForm.workstation_id,
      service_item_id: createDialogForm.service_item_id,
      start_time: dayjs(createDialogForm.start_time).format('YYYY-MM-DD HH:mm:ss'),
      remark: createDialogForm.remark || null,
    })
    // 409 冲突（发型师/工位冲突）由 request.js 拦截器统一 ElMessage 提示
    ElMessage.success('预约成功')
    dialogVisible.value = false
    fetchData()
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div>
    <el-card>
      <el-space>
        <el-date-picker :model-value="selectedDate" type="date" value-format="YYYY-MM-DD"
          @update:model-value="changeDate" />
        <el-button type="success" @click="openCreate">新增预约</el-button>
        <el-button @click="fetchData">刷新</el-button>
        <span style="color: #909399; font-size: 13px">
          横轴：时间（{{ OPEN_HOUR }}:00~{{ CLOSE_HOUR }}:00，每格 {{ SLOT_MINUTES }} 分钟）；纵轴：发型师
        </span>
      </el-space>
    </el-card>

    <!-- 日历网格 -->
    <el-card v-loading="loading" style="margin-top: 12px">
      <table class="calendar">
        <thead>
          <tr>
            <th class="tech-col">发型师</th>
            <th v-for="s in slots" :key="s.valueOf()" class="time-col">
              {{ s.minute() === 0 ? s.format('HH:mm') : '' }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="tech in technicians" :key="tech.id">
            <td class="tech-col">
              <div>{{ tech.name }}</div>
              <div class="tech-level">{{ tech.level }}</div>
            </td>
            <template v-for="(cell, idx) in rowCells(tech.id)" :key="`${tech.id}-${idx}`">
              <td v-if="cell.type === 'empty'" class="slot-empty"
                :title="`${cell.slot.format('HH:mm')} 空闲（点击新建预约）`"
                @click="onCellClick(cell)" />
              <td v-else class="slot-appt" :colspan="cell.span">
                <div class="appt" :class="`appt-${statusTag[cell.appt.status]}`">
                  <div class="appt-title">{{ cell.appt.member_name }} · {{ cell.appt.service_name }}</div>
                  <div class="appt-sub">
                    {{ dayjs(cell.appt.start_time).format('HH:mm') }}~{{ dayjs(cell.appt.end_time).format('HH:mm') }}
                    · {{ cell.appt.workstation_name }} · {{ statusText[cell.appt.status] }}
                  </div>
                </div>
              </td>
            </template>
          </tr>
        </tbody>
      </table>
      <el-empty v-if="!technicians.length" description="暂无发型师，请先在发型师管理中添加" />
    </el-card>

    <!-- 新增预约 -->
    <el-dialog v-model="dialogVisible" title="新增预约" width="640px">
      <el-form ref="formRef" :model="createDialogForm" :rules="rules" label-width="100px">
        <el-form-item label="会员" prop="member_id">
          <el-select v-model="createDialogForm.member_id" filterable remote :remote-method="searchMember"
            :loading="memberSearching" placeholder="输入姓名 / 手机号搜索" style="width: 100%">
            <el-option v-for="m in memberOptions" :key="m.id"
              :label="`${m.name}（${m.phone}，余额 ¥${m.balance}）`" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="服务项目" prop="service_item_id">
          <el-select v-model="createDialogForm.service_item_id" placeholder="选择项目" style="width: 100%">
            <el-option v-for="s in serviceOptions" :key="s.id"
              :label="`${s.name}（${s.duration_minutes}分钟 / 会员价¥${s.member_price}）`" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="selectedService" label="项目信息">
          <el-tag>时长 {{ selectedService.duration_minutes }} 分钟</el-tag>
          <el-tag type="warning" style="margin-left: 8px">会员价 ¥{{ selectedService.member_price }}</el-tag>
          <el-tag type="success" style="margin-left: 8px">分类 {{ selectedService.category }}</el-tag>
        </el-form-item>
        <el-form-item label="发型师" prop="technician_id">
          <el-select v-model="createDialogForm.technician_id" placeholder="选择发型师" style="width: 100%">
            <el-option v-for="t in technicians" :key="t.id"
              :label="`${t.name}（${t.level}）`" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <el-date-picker v-model="createDialogForm.start_time" type="datetime"
            format="YYYY-MM-DD HH:mm" value-format="YYYY-MM-DD HH:mm:ss"
            :disabled-date="(d) => d.getTime() < dayjs().startOf('day').valueOf()"
            placeholder="选择时间" style="width: 100%" />
          <span v-if="endTimeText" style="color: #67c23a; font-size: 13px; margin-top: 4px">
            预计结束时间：{{ endTimeText }}（自动按项目时长计算）
          </span>
        </el-form-item>
        <el-form-item label="工位" prop="workstation_id">
          <el-select v-model="createDialogForm.workstation_id" placeholder="选择工位" style="width: 100%">
            <el-option v-for="w in workstationOptions" :key="w.id" :label="w.name" :value="w.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="createDialogForm.remark" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitCreate">提交预约</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.calendar {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
}
.calendar th,
.calendar td {
  border: 1px solid #ebeef5;
  text-align: center;
  font-size: 12px;
  padding: 2px;
}
.time-col {
  min-width: 42px;
  height: 32px;
  background: #f5f7fa;
  color: #606266;
}
.tech-col {
  width: 96px;
  background: #f5f7fa;
  font-weight: 600;
}
.tech-level {
  font-size: 11px;
  color: #909399;
  font-weight: 400;
}
.slot-empty {
  height: 34px;
  cursor: pointer;
  background: #fff;
}
.slot-empty:hover {
  background: #ecf5ff;
}
.slot-appt {
  height: 34px;
  padding: 2px 4px;
}
.appt {
  height: 100%;
  border-radius: 4px;
  padding: 2px 6px;
  text-align: left;
  overflow: hidden;
}
.appt-title {
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.appt-sub {
  color: rgba(255, 255, 255, 0.85);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.appt-primary { background: #409eff; color: #fff; }
.appt-warning { background: #e6a23c; color: #fff; }
.appt-success { background: #67c23a; color: #fff; }
.appt-info { background: #909399; color: #fff; }
.appt-danger { background: #f56c6c; color: #fff; }
</style>
