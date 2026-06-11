import request from './request'

export function getStatistics() {
  return request.get('/admin/statistics')
}

export function getUserStatistics() {
  return request.get('/user/statistics')
}
