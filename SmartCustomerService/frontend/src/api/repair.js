import request from './request'

export function getMyRepairOrders(params) {
  return request.get('/user/repair-orders', { params })
}

export function createRepairOrder(data) {
  return request.post('/user/repair-orders', data)
}

export function getRepairOrderDetail(id) {
  return request.get(`/user/repair-orders/${id}`)
}

export function getAllRepairOrders(params) {
  return request.get('/admin/repair-orders', { params })
}

export function updateRepairOrderStatus(id, data) {
  return request.put(`/admin/repair-orders/${id}/status`, data)
}
