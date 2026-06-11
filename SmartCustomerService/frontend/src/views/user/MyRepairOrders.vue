<template>
  <div class="repair-orders-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>我的维修单</span>
        </div>
      </template>
      
      <el-table :data="orders" stripe v-loading="loading">
        <el-table-column prop="order_number" label="工单号" width="180" />
        <el-table-column prop="product_name" label="产品" />
        <el-table-column prop="fault_type" label="故障类型" width="120" />
        <el-table-column prop="fault_description" label="故障描述" show-overflow-tooltip />
        <el-table-column prop="status_name" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status_id)">{{ row.status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="viewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchOrders"
        @current-change="fetchOrders"
        style="margin-top: 20px; justify-content: center;"
      />
    </el-card>

    <el-dialog v-model="detailVisible" title="维修单详情" width="700px">
      <el-descriptions :column="2" border v-if="currentOrder">
        <el-descriptions-item label="工单号">{{ currentOrder.order_number }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(currentOrder.status_id)">{{ currentOrder.status_name }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="产品名称">{{ currentOrder.product_name }}</el-descriptions-item>
        <el-descriptions-item label="序列号">{{ currentOrder.serial_number }}</el-descriptions-item>
        <el-descriptions-item label="故障类型">{{ currentOrder.fault_type }}</el-descriptions-item>
        <el-descriptions-item label="故障描述" :span="2">{{ currentOrder.fault_description }}</el-descriptions-item>
        <el-descriptions-item label="维修结果" :span="2" v-if="currentOrder.repair_result">
          {{ currentOrder.repair_result }}
        </el-descriptions-item>
        <el-descriptions-item label="维修费用" v-if="currentOrder.repair_cost">
          ¥{{ currentOrder.repair_cost }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ currentOrder.created_at }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getMyRepairOrders } from '../../api/repair'

const loading = ref(false)
const orders = ref([])
const detailVisible = ref(false)
const currentOrder = ref(null)

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

onMounted(() => {
  fetchOrders()
})

async function fetchOrders() {
  loading.value = true
  try {
    const res = await getMyRepairOrders({
      page: pagination.page,
      page_size: pagination.pageSize
    })
    orders.value = res.items || []
    pagination.total = res.total || 0
  } catch (error) {
    ElMessage.error('获取维修单失败')
  } finally {
    loading.value = false
  }
}

function viewDetail(row) {
  currentOrder.value = row
  detailVisible.value = true
}

function getStatusType(statusId) {
  const types = { 1: 'warning', 2: 'info', 3: '', 4: 'info', 5: 'success', 6: 'info' }
  return types[statusId] || ''
}
</script>

<style scoped>
.repair-orders-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
