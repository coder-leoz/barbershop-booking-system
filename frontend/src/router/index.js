// 路由定义与守卫：未登录访问业务页面一律跳登录
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/store/auth'

const routes = [
  { path: '/login', name: 'login', component: () => import('@/views/login/LoginView.vue') },
  {
    path: '/',
    component: () => import('@/layout/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('@/views/dashboard/DashboardView.vue'), meta: { title: '工作台' } },
      { path: 'members', name: 'members', component: () => import('@/views/member/MemberList.vue'), meta: { title: '会员管理' } },
      { path: 'service-items', name: 'service-items', component: () => import('@/views/service/ServiceList.vue'), meta: { title: '服务项目' } },
      { path: 'technicians', name: 'technicians', component: () => import('@/views/barber/TechnicianList.vue'), meta: { title: '发型师管理' } },
      { path: 'workstations', name: 'workstations', component: () => import('@/views/workstation/WorkstationList.vue'), meta: { title: '工位管理' } },
      { path: 'appointments', name: 'appointments', component: () => import('@/views/booking/AppointmentList.vue'), meta: { title: '预约列表' } },
      { path: 'appointments/calendar', name: 'calendar', component: () => import('@/views/booking/CalendarView.vue'), meta: { title: '预约日历' } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫：无 Token 只能访问登录页
router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.path !== '/login' && !auth.isLoggedIn) {
    return '/login'
  }
  if (to.path === '/login' && auth.isLoggedIn) {
    return '/'
  }
})

export default router
