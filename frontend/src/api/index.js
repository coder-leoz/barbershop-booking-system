// 后端接口定义
import request from './request'

// ===== 认证 =====
export const login = (data) => request.post('/auth/login', data)

// ===== 会员 =====
export const listMembers = (params) => request.get('/members', { params })
export const createMember = (data) => request.post('/members', data)
export const updateMember = (id, data) => request.put(`/members/${id}`, data)
export const deleteMember = (id) => request.delete(`/members/${id}`)
export const rechargeMember = (id, data) => request.post(`/members/${id}/recharge`, data)

// ===== 服务项目 =====
export const listServiceItems = (params) => request.get('/service-items', { params })
export const createServiceItem = (data) => request.post('/service-items', data)
export const updateServiceItem = (id, data) => request.put(`/service-items/${id}`, data)
export const deleteServiceItem = (id) => request.delete(`/service-items/${id}`)

// ===== 发型师与排班 =====
export const listTechnicians = (params) => request.get('/technicians', { params })
export const createTechnician = (data) => request.post('/technicians', data)
export const updateTechnician = (id, data) => request.put(`/technicians/${id}`, data)
export const deleteTechnician = (id) => request.delete(`/technicians/${id}`)
export const listSchedules = (id, params) => request.get(`/technicians/${id}/schedules`, { params })
export const createSchedule = (id, data) => request.post(`/technicians/${id}/schedules`, data)
export const deleteSchedule = (id, scheduleId) =>
  request.delete(`/technicians/${id}/schedules/${scheduleId}`)

// ===== 工位 =====
export const listWorkstations = (params) => request.get('/workstations', { params })
export const createWorkstation = (data) => request.post('/workstations', data)
export const updateWorkstation = (id, data) => request.put(`/workstations/${id}`, data)
export const deleteWorkstation = (id) => request.delete(`/workstations/${id}`)

// ===== 预约 =====
export const listAppointments = (params) => request.get('/appointments', { params })
export const getCalendar = (date) => request.get('/appointments/calendar', { params: { date } })
export const createAppointment = (data) => request.post('/appointments', data)
export const rescheduleAppointment = (id, data) =>
  request.put(`/appointments/${id}/reschedule`, data)
export const cancelAppointment = (id) => request.put(`/appointments/${id}/cancel`)
export const arriveAppointment = (id) => request.put(`/appointments/${id}/arrive`)
export const completeAppointment = (id) => request.put(`/appointments/${id}/complete`)
