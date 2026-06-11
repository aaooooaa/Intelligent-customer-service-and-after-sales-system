<template>
  <div class="product-manage-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>产品管理</span>
          <el-button type="primary" @click="showDialog('add')">
            <el-icon><Plus /></el-icon> 添加产品
          </el-button>
        </div>
      </template>

      <el-table :data="products" stripe v-loading="loading">
        <el-table-column prop="product_id" label="ID" width="80" />
        <el-table-column label="图片" width="80">
          <template #default="{ row }">
            <el-image v-if="row.image_url" :src="imgUrl(row.image_url)" style="width:50px;height:50px;border-radius:4px" fit="cover" preview-teleported />
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="product_name" label="产品名称" />
        <el-table-column prop="model_number" label="型号" width="150" />
        <el-table-column prop="category_name" label="分类" width="120" />
        <el-table-column prop="price" label="价格" width="120">
          <template #default="{ row }">¥{{ row.price }}</template>
        </el-table-column>
        <el-table-column prop="warranty_period" label="保修期(月)" width="100" />
        <el-table-column prop="stock_quantity" label="库存" width="100" />
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '在售' : '下架' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="showDialog('edit', row)">编辑</el-button>
            <el-button type="success" link @click="showSerialDialog(row)">序列号</el-button>
            <el-button type="danger" link @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchProducts"
        @current-change="fetchProducts"
        style="margin-top: 20px; justify-content: center;"
      />
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="600px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="100px">
        <el-form-item label="产品名称" prop="product_name">
          <el-input v-model="form.product_name" placeholder="请输入产品名称" />
        </el-form-item>
        <el-form-item label="型号" prop="model_number">
          <el-input v-model="form.model_number" placeholder="请输入型号" />
        </el-form-item>
        <el-form-item label="分类" prop="category_id">
          <el-select v-model="form.category_id" placeholder="请选择分类" style="width: 100%;">
            <el-option 
              v-for="cat in categories" 
              :key="cat.category_id" 
              :label="cat.category_name" 
              :value="cat.category_id" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="价格" prop="price">
          <el-input-number v-model="form.price" :min="0" :precision="2" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="成本" prop="cost">
          <el-input-number v-model="form.cost" :min="0" :precision="2" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="保修期(月)" prop="warranty_period">
          <el-input-number v-model="form.warranty_period" :min="0" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="规格参数" prop="specs">
          <el-input v-model="form.specs" type="textarea" :rows="3" placeholder="请输入规格参数" />
        </el-form-item>
        <el-form-item label="产品图片">
          <el-upload
            class="product-upload"
            :show-file-list="false"
            :before-upload="beforeUpload"
            :http-request="handleUpload"
            accept="image/png,image/jpeg,image/gif,image/webp"
          >
            <img v-if="imageUrl" :src="imageUrl" class="upload-preview" />
            <el-icon v-else class="upload-icon"><Plus /></el-icon>
          </el-upload>
          <el-button v-if="imageUrl" type="danger" link size="small" @click="imageUrl = ''">移除图片</el-button>
        </el-form-item>
        <el-form-item label="库存" prop="stock_quantity">
          <el-input-number v-model="form.stock_quantity" :min="0" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="状态" prop="is_active">
          <el-switch v-model="form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>

    <!-- 序列号管理对话框 -->
    <el-dialog v-model="serialDialogVisible" :title="'序列号管理 - ' + serialProduct.product_name" width="800px">
      <div class="serial-stats">
        <el-tag type="info">总数：{{ serialStats.total }}</el-tag>
        <el-tag type="warning">已使用：{{ serialStats.used_count }}</el-tag>
        <el-tag type="success">未使用：{{ serialStats.unused_count }}</el-tag>
      </div>

      <div class="serial-toolbar">
        <div>
          <el-radio-group v-model="serialFilter" @change="fetchSerialData" size="small">
            <el-radio-button value="all">全部</el-radio-button>
            <el-radio-button value="unused">未使用</el-radio-button>
            <el-radio-button value="used">已使用</el-radio-button>
          </el-radio-group>
        </div>
        <div class="serial-generate">
          <el-input-number v-model="generateCount" :min="10" :max="500" :step="10" size="small" style="width: 120px;"/>
          <el-button type="primary" size="small" @click="handleGenerateSerials" :loading="generating">
            批量生成
          </el-button>
        </div>
      </div>

      <el-table :data="serialData" stripe max-height="400" v-loading="serialLoading" size="small" style="width: 100%;">
        <el-table-column prop="serial_number" label="序列号" width="220" show-overflow-tooltip />
        <el-table-column prop="is_used" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_used ? 'warning' : 'success'" size="small">
              {{ row.is_used ? '已用' : '可用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="username" label="绑定用户" width="120">
          <template #default="{ row }">
            <span v-if="row.username">{{ row.username }}({{ row.real_name }})</span>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="生成时间" width="160" />
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getProductList, createProduct, updateProduct, deleteProduct, getProductCategories, generateSerials, getProductSerials, uploadProductImage } from '../../api/product'

const loading = ref(false)
const submitting = ref(false)
const products = ref([])
const categories = ref([])
const dialogVisible = ref(false)
const dialogType = ref('add')
const formRef = ref(null)
const imageUrl = ref('')

function imgUrl(path) {
  if (!path) return ''
  if (path.startsWith('http')) return path
  return path  // Vite proxy 会转发 /uploads 到后端
}

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const form = reactive({
  product_name: '',
  model_number: '',
  category_id: null,
  price: 0,
  cost: 0,
  warranty_period: 12,
  specs: '',
  stock_quantity: 0,
  is_active: true,
  image_url: ''
})

const rules = {
  product_name: [{ required: true, message: '请输入产品名称', trigger: 'blur' }],
  model_number: [{ required: true, message: '请输入型号', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  price: [{ required: true, message: '请输入价格', trigger: 'blur' }]
}

const dialogTitle = computed(() => dialogType.value === 'add' ? '添加产品' : '编辑产品')

onMounted(() => {
  fetchProducts()
  fetchCategories()
})

async function fetchProducts() {
  loading.value = true
  try {
    const res = await getProductList({
      page: pagination.page,
      page_size: pagination.pageSize
    })
    products.value = res.items || []
    pagination.total = res.total || 0
  } catch (error) {
    ElMessage.error('获取产品列表失败')
  } finally {
    loading.value = false
  }
}

async function fetchCategories() {
  try {
    const res = await getProductCategories()
    categories.value = res || []
  } catch (error) {
    console.error('获取分类失败', error)
  }
}

function showDialog(type, row = null) {
  dialogType.value = type
  if (type === 'edit' && row) {
    Object.assign(form, row)
    imageUrl.value = row.image_url ? imgUrl(row.image_url) : ''
  } else {
    Object.keys(form).forEach(key => {
      if (key === 'is_active') form[key] = true
      else if (key === 'price' || key === 'cost') form[key] = 0
      else if (key === 'warranty_period' || key === 'stock_quantity') form[key] = 0
      else form[key] = ''
    })
    imageUrl.value = ''
  }
  dialogVisible.value = true
}

// 上传相关
function beforeUpload(file) {
  const isImage = /^image\/(jpeg|png|gif|webp)$/.test(file.type)
  const isLt16M = file.size / 1024 / 1024 < 16
  if (!isImage) {
    ElMessage.error('仅支持 jpg/png/gif/webp 格式')
    return false
  }
  if (!isLt16M) {
    ElMessage.error('图片大小不能超过 16MB')
    return false
  }
  return true
}

async function handleUpload(options) {
  try {
    const res = await uploadProductImage(options.file)
    form.image_url = res.url
    imageUrl.value = imgUrl(res.url)
    ElMessage.success('上传成功')
  } catch (err) {
    ElMessage.error('上传失败')
  }
}

async function submitForm() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    if (dialogType.value === 'add') {
      await createProduct(form)
      ElMessage.success('添加成功')
    } else {
      await updateProduct(form.product_id, form)
      ElMessage.success('更新成功')
    }
    dialogVisible.value = false
    fetchProducts()
  } catch (error) {
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm('确定要删除该产品吗？', '提示', { type: 'warning' })
    await deleteProduct(row.product_id)
    ElMessage.success('删除成功')
    fetchProducts()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// ── 序列号管理 ──

const serialDialogVisible = ref(false)
const serialProduct = ref({})
const serialData = ref([])
const serialStats = ref({ total: 0, used_count: 0, unused_count: 0 })
const serialFilter = ref('all')
const serialLoading = ref(false)
const generating = ref(false)
const generateCount = ref(50)

function showSerialDialog(row) {
  serialProduct.value = row
  serialFilter.value = 'all'
  serialDialogVisible.value = true
  fetchSerialData()
}

async function fetchSerialData() {
  serialLoading.value = true
  try {
    const res = await getProductSerials(serialProduct.value.product_id, serialFilter.value)
    serialData.value = res.serials || []
    serialStats.value = res.stats || { total: 0, used_count: 0, unused_count: 0 }
  } catch (error) {
    ElMessage.error('获取序列号失败')
  } finally {
    serialLoading.value = false
  }
}

async function handleGenerateSerials() {
  generating.value = true
  try {
    const res = await generateSerials(serialProduct.value.product_id, generateCount.value)
    ElMessage.success(res.message || '生成成功')
    fetchSerialData()
  } catch (error) {
    ElMessage.error('生成失败')
  } finally {
    generating.value = false
  }
}
</script>

<style scoped>
.product-manage-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.serial-stats {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.serial-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.serial-generate {
  display: flex;
  gap: 8px;
  align-items: center;
}

.text-muted {
  color: #ccc;
}

.product-upload :deep(.el-upload) {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  width: 120px;
  height: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: border-color 0.3s;
}
.product-upload :deep(.el-upload:hover) {
  border-color: #409EFF;
}
.upload-preview {
  width: 118px;
  height: 118px;
  object-fit: cover;
  border-radius: 6px;
}
.upload-icon {
  font-size: 28px;
  color: #8c939d;
}
</style>
