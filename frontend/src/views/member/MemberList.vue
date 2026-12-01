<script setup>
// 会员管理：列表、分页、搜索、新增/编辑、充值
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createMember, deleteMember, listMembers, rechargeMember, updateMember,
} from '@/api'

// ===== 列表与搜索 =====
const loading = ref(false)
const rows = ref([])
const total = ref(0)
const query = reactive({ keyword: '', page: 1, size: 10 })

async function fetchData() {
  loading.value = true
  try {
    const data = await listMembers(query)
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

onMounted(fetchData)

// 等级标签颜色
const levelType = { NORMAL: 'info', SILVER: '', GOLD: 'warning', DIAMOND: 'danger' }
const levelText = { NORMAL: '普通卡', SILVER: '银卡', GOLD: '金卡', DIAMOND: '钻石卡' }
const genderText = { MALE: '男', FEMALE: '女', UNKNOWN: '未知' }

// ===== 新增 / 编辑弹窗 =====
const dialogVisible = ref(false)
const dialogTitle = ref('新增会员')
const formRef = ref()
const editingId = ref(null)
const form = reactive({
  name: '', phone: '', gender: 'UNKNOWN', level: 'NORMAL', discount_rate: null,
  balance: 0, remark: '',
})

// 表单校验：必填 + 手机号格式
const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1\d{10}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
}

function openCreate() {
  editingId.value = null
  dialogTitle.value = '新增会员'
  Object.assign(form, { name: '', phone: '', gender: 'UNKNOWN', level: 'NORMAL', discount_rate: null, balance: 0, remark: '' })
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  dialogTitle.value = '编辑会员'
  Object.assign(form, {
    name: row.name, phone: row.phone, gender: row.gender, level: row.level,
    discount_rate: Number(row.discount_rate), balance: 0, remark: row.remark,
  })
  dialogVisible.value = true
}

async function submitForm() {
  await formRef.value.validate()
  if (editingId.value) {
    // 编辑：只提交可编辑字段
    await updateMember(editingId.value, {
      name: form.name, phone: form.phone, gender: form.gender,
      level: form.level, discount_rate: form.discount_rate, remark: form.remark,
    })
    ElMessage.success('更新成功')
  } else {
    await createMember({
      name: form.name, phone: form.phone, gender: form.gender, level: form.level,
      ...(form.discount_rate ? { discount_rate: form.discount_rate } : {}),
      balance: form.balance, remark: form.remark || null,
    })
    ElMessage.success('创建成功')
  }
  dialogVisible.value = false
  fetchData()
}

// ===== 删除 =====
async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除会员「${row.name}」吗？`, '警告', { type: 'warning' })
  await deleteMember(row.id)
  ElMessage.success('删除成功')
  fetchData()
}

// ===== 充值弹窗 =====
const rechargeVisible = ref(false)
const rechargeFormRef = ref()
const rechargeTarget = ref(null)
const rechargeForm = reactive({ amount: null })
const rechargeRules = {
  amount: [{ required: true, message: '请输入充值金额', trigger: 'blur' }],
}

function openRecharge(row) {
  rechargeTarget.value = row
  rechargeForm.amount = null
  rechargeVisible.value = true
}

async function submitRecharge() {
  await rechargeFormRef.value.validate()
  const data = await rechargeMember(rechargeTarget.value.id, { amount: rechargeForm.amount })
  ElMessage.success(`充值成功，当前余额 ¥${data.balance}`)
  rechargeVisible.value = false
  fetchData()
}
</script>

<template>
  <div>
    <!-- 搜索栏 -->
    <el-card>
      <el-space>
        <el-input v-model="query.keyword" placeholder="姓名 / 手机号" clearable style="width: 220px"
          @keyup.enter="search" />
        <el-button type="primary" @click="search">搜索</el-button>
        <el-button type="success" @click="openCreate">新增会员</el-button>
      </el-space>
    </el-card>

    <!-- 列表 -->
    <el-card style="margin-top: 12px">
      <el-table v-loading="loading" :data="rows" border>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="phone" label="手机号" width="130" />
        <el-table-column label="性别" width="80">
          <template #default="{ row }">{{ genderText[row.gender] }}</template>
        </el-table-column>
        <el-table-column label="等级" width="100">
          <template #default="{ row }">
            <el-tag :type="levelType[row.level]">{{ levelText[row.level] }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="折扣" width="80">
          <template #default="{ row }">{{ (Number(row.discount_rate) * 10).toFixed(0) }} 折</template>
        </el-table-column>
        <el-table-column label="储值余额" width="110">
          <template #default="{ row }">
            <span style="color: #e6a23c; font-weight: 600">¥{{ row.balance }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" show-overflow-tooltip />
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="warning" @click="openRecharge(row)">充值</el-button>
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
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="form.phone" maxlength="11" />
        </el-form-item>
        <el-form-item label="性别">
          <el-radio-group v-model="form.gender">
            <el-radio value="MALE">男</el-radio>
            <el-radio value="FEMALE">女</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="等级">
          <el-select v-model="form.level" style="width: 100%">
            <el-option label="普通卡（无折扣）" value="NORMAL" />
            <el-option label="银卡（9 折）" value="SILVER" />
            <el-option label="金卡（8 折）" value="GOLD" />
            <el-option label="钻石卡（7 折）" value="DIAMOND" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="!editingId" label="初始储值">
          <el-input-number v-model="form.balance" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <!-- 充值弹窗 -->
    <el-dialog v-model="rechargeVisible" title="储值充值" width="400px">
      <p style="margin-top: 0">
        会员：<b>{{ rechargeTarget?.name }}</b>（当前余额 ¥{{ rechargeTarget?.balance }}）
      </p>
      <el-form ref="rechargeFormRef" :model="rechargeForm" :rules="rechargeRules">
        <el-form-item label="充值金额" prop="amount">
          <el-input-number v-model="rechargeForm.amount" :min="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rechargeVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRecharge">确认充值</el-button>
      </template>
    </el-dialog>
  </div>
</template>
