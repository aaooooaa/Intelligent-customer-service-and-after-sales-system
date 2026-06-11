import request from './request'

export function getProductList(params) {
  return request.get('/products', { params })
}

export function getProductDetail(id) {
  return request.get(`/products/${id}`)
}

export function createProduct(data) {
  return request.post('/products', data)
}

export function updateProduct(id, data) {
  return request.put(`/products/${id}`, data)
}

export function deleteProduct(id) {
  return request.delete(`/products/${id}`)
}

export function getProductCategories() {
  return request.get('/products/categories')
}

export function generateSerials(productId, count) {
  return request.post(`/products/${productId}/serials/generate`, { count })
}

export function getProductSerials(productId, status) {
  return request.get(`/products/${productId}/serials`, { params: { status } })
}

export function uploadProductImage(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post('/products/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}
