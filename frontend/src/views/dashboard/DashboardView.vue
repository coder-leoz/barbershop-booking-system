<script setup>
// 工作台：今日预约概览入口
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import dayjs from 'dayjs'
import { getCalendar } from '@/api'

const router = useRouter()
const today = dayjs().format('YYYY-MM-DD')
const items = ref([])

onMounted(async () => {
  items.value = (await getCalendar(today)).items
})
</script>

<template>
  <div>
    <el-row :gutter="16">
      <el-col :span="8">
        <el-card>
          <div class="stat-num">{{ items.length }}</div>
          <div class="stat-label">今日预约总数</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <div class="stat-num">{{ items.filter(i => ['BOOKED', 'RESCHEDULED'].includes(i.status)).length }}</div>
          <div class="stat-label">待到店</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card>
          <div class="stat-num">{{ items.filter(i => ['ARRIVED', 'SERVING'].includes(i.status)).length }}</div>
          <div class="stat-label">服务中</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 16px">
      <el-space>
        <el-button type="primary" @click="router.push('/appointments/calendar')">进入预约日历</el-button>
        <el-button @click="router.push('/appointments')">预约列表</el-button>
        <el-button @click="router.push('/members')">会员管理</el-button>
      </el-space>
    </el-card>
  </div>
</template>

<style scoped>
.stat-num {
  font-size: 32px;
  font-weight: 700;
  text-align: center;
}
.stat-label {
  text-align: center;
  color: #909399;
  margin-top: 8px;
}
</style>
