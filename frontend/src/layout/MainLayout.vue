<script setup>
// 主布局：侧边菜单 + 顶栏（当前用户 + 退出登录）
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/store/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

// 退出登录
async function handleLogout() {
  await ElMessageBox.confirm('确定退出登录吗？', '提示', { type: 'warning' })
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <el-container style="height: 100vh">
    <el-aside width="210px">
      <div class="logo">理发店预约系统</div>
      <el-menu :default-active="route.path" router background-color="#304156" text-color="#bfcbd9"
        active-text-color="#ffd04b">
        <el-menu-item index="/dashboard">工作台</el-menu-item>
        <el-menu-item index="/appointments/calendar">预约日历</el-menu-item>
        <el-menu-item index="/appointments">预约列表</el-menu-item>
        <el-menu-item index="/members">会员管理</el-menu-item>
        <el-menu-item index="/service-items">服务项目</el-menu-item>
        <el-menu-item index="/technicians">发型师管理</el-menu-item>
        <el-menu-item index="/workstations">工位管理</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <span class="page-title">{{ route.meta.title }}</span>
        <div>
          <el-tag size="small" effect="plain" style="margin-right: 8px">
            {{ auth.user?.role === 'ADMIN' ? '管理员' : '员工' }}
          </el-tag>
          <span style="margin-right: 16px">{{ auth.user?.username }}</span>
          <el-button size="small" @click="handleLogout">退出登录</el-button>
        </div>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.logo {
  height: 60px;
  line-height: 60px;
  text-align: center;
  color: #fff;
  font-weight: 600;
  background: #2b3a4d;
}
.el-aside {
  background: #304156;
}
.el-menu {
  border-right: none;
}
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e4e7ed;
  background: #fff;
}
.page-title {
  font-size: 16px;
  font-weight: 600;
}
</style>
