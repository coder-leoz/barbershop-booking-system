// Axios 封装：自动携带 JWT、统一处理错误提示、401 跳登录
import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

// 请求拦截器：自动携带 JWT
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器：统一解包与错误提示
request.interceptors.response.use(
  (response) => {
    const body = response.data
    // 统一响应结构：code 非 0 视为业务错误（409 冲突等提示由后端 message 给出）
    if (body && body.code !== 0) {
      ElMessage.error(body.message || '操作失败')
      return Promise.reject(new Error(body.message))
    }
    return body.data
  },
  (error) => {
    const status = error.response?.status
    const message = error.response?.data?.message || '网络异常，请稍后重试'

    if (status === 401) {
      // 登录过期/未登录：清除凭证并跳登录页（用 location 避免与 router 循环依赖）
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      ElMessage.error(message)
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    } else {
      // 409 冲突（发型师冲突/工位冲突/预约已被修改）等直接展示后端 message
      ElMessage.error(message)
    }
    return Promise.reject(error)
  },
)

export default request
