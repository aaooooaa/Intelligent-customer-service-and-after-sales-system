<template>
  <div class="products-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>我的产品</span>
          <el-button type="primary" @click="$router.push('/user/bind-product')">
            <el-icon><Plus /></el-icon> 绑定新产品
          </el-button>
        </div>
      </template>
      
      <el-table :data="products" stripe v-loading="loading">
        <el-table-column label="图片" width="80">
          <template #default="{ row }">
            <el-image v-if="row.image_url" :src="imgUrl(row.image_url)" style="width:50px;height:50px;border-radius:4px" fit="cover" preview-teleported />
            <span v-else class="no-img">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="product_name" label="产品名称" />
        <el-table-column prop="serial_number" label="序列号" width="180" show-overflow-tooltip />
        <el-table-column prop="model_number" label="型号" width="150" />
        <el-table-column prop="purchase_date" label="购买日期" width="120" />
        <el-table-column prop="warranty_expire" label="保修到期" width="120" />
        <el-table-column prop="warranty_status" label="保修状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.warranty_status === '在保' ? 'success' : 'danger'">
              {{ row.warranty_status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status_name" label="绑定状态" width="100">
          <template #default="{ row }">
            <el-tag>{{ row.status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="viewDetail(row)">详情</el-button>
            <el-button 
              type="danger" 
              link 
              @click="handleUnbind(row)" 
              :disabled="row.binding_status !== 1"
            >
              解绑
            </el-button>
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

    <el-dialog v-model="detailVisible" title="产品详情" width="600px">
      <el-descriptions :column="2" border v-if="currentProduct">
        <el-descriptions-item label="产品图片" v-if="currentProduct.image_url">
          <el-image :src="imgUrl(currentProduct.image_url)" style="width:100px;height:100px;border-radius:4px" fit="cover" />
        </el-descriptions-item>
        <el-descriptions-item label="序列号">{{ currentProduct.serial_number }}</el-descriptions-item>
        <el-descriptions-item label="产品名称">{{ currentProduct.product_name }}</el-descriptions-item>
        <el-descriptions-item label="型号">{{ currentProduct.model_number }}</el-descriptions-item>
        <el-descriptions-item label="价格">¥{{ currentProduct.price }}</el-descriptions-item>
        <el-descriptions-item label="购买日期">{{ currentProduct.purchase_date }}</el-descriptions-item>
        <el-descriptions-item label="保修开始">{{ currentProduct.warranty_start }}</el-descriptions-item>
        <el-descriptions-item label="保修到期">{{ currentProduct.warranty_expire }}</el-descriptions-item>
        <el-descriptions-item label="保修状态">
          <el-tag :type="currentProduct.warranty_status === '在保' ? 'success' : 'danger'">
            {{ currentProduct.warranty_status }}
          </el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getMyProducts, unbindProduct } from '../../api/binding'

const loading = ref(false)
const products = ref([])
const detailVisible = ref(false)
const currentProduct = ref(null)

function imgUrl(path) {
  if (!path) return ''
  if (path.startsWith('http')) return path
  return path
}

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

onMounted(() => {
  fetchProducts()
})

async function fetchProducts() {
  loading.value = true
  try {
    const res = await getMyProducts({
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

function viewDetail(row) {
  currentProduct.value = row
  detailVisible.value = true
}

async function handleUnbind(row) {
  try {
    await ElMessageBox.confirm('确定要解绑该产品吗？', '提示', {
      type: 'warning'
    })
    await unbindProduct(row.binding_id)
    ElMessage.success('解绑成功')
    fetchProducts()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('解绑失败')
    }
  }
}
</script>

<style scoped>
.products-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.no-img {
  color: #ccc;
}
</style>
