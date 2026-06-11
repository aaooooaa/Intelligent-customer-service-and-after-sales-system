import request from './request'

export function getMyProducts(params) {
  return request.get('/user/products', { params })
}

export function bindProduct(data) {
  return request.post('/user/products/bind', data)
}

export function unbindProduct(id) {
  return request.delete(`/user/products/${id}`)
}

export function getProductInfoBySerial(serialNumber) {
  return request.get('/user/products/serial/' + serialNumber)
}
