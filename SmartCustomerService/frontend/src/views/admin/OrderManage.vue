<template>
  <div class="order-manage-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>维修工单管理</span>
        </div>
      </template>

      <div class="filter-bar">
        <el-select v-model="filterStatus" placeholder="工单状态" clearable style="width: 150px;">
          <el-option 
            v-for="s in statusList" 
            :key="s.status_id" 
            :label="s.status_name" 
            :value="s.status_id" 
          />
        </el-select>
        <el-input 
          v-model="searchKeyword" 
          placeholder="搜索工单号/用户" 
          style="width: 200px;"
          clearable
        />
        <el-button type="primary" @click="fetchOrders">搜索</el-button>
      </div>

      <el-table :data="orders" stripe v-loading="loading" style="margin-top: 20px;">
        <el-table-column prop="order_number" label="工单号" width="180" />
        <el-table-column prop="username" label="用户" width="120" />
        <el-table-column prop="real_name" label="姓名" width="100" />
        <el-table-column prop="phone" label="电话" width="120" />
        <el-table-column prop="product_name" label="产品" show-overflow-tooltip />
        <el-table-column prop="fault_type" label="故障类型" width="100" />
        <el-table-column prop="status_name" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status_id)">{{ row.status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="showDetail(row)">详情</el-button>
            <el-button type="warning" link @click="showUpdateStatus(row)">处理</el-button>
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

    <el-dialog v-model="detailVisible" title="工单详情" width="700px">
      <el-descriptions :column="2" border v-if="currentOrder">
        <el-descriptions-item label="工单号">{{ currentOrder.order_number }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(currentOrder.status_id)">{{ currentOrder.status_name }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="用户名">{{ currentOrder.username }}</el-descriptions-item>
        <el-descriptions-item label="真实姓名">{{ currentOrder.real_name }}</el-descriptions-item>
        <el-descriptions-item label="联系电话">{{ currentOrder.phone }}</el-descriptions-item>
        <el-descriptions-item label="产品名称">{{ currentOrder.product_name }}</el-descriptions-item>
        <el-descriptions-item label="序列号">{{ currentOrder.serial_number }}</el-descriptions-item>
        <el-descriptions-item label="故障类型">{{ currentOrder.fault_type }}</el-descriptions-item>
        <el-descriptions-item label="故障描述" :span="2">{{ currentOrder.fault_description }}</el-descriptions-item>
        <el-descriptions-item label="预约时间" v-if="currentOrder.appointment_date">
          {{ currentOrder.appointment_date }}
        </el-descriptions-item>
        <el-descriptions-item label="维修结果" :span="2" v-if="currentOrder.repair_result">
          {{ currentOrder.repair_result }}
        </el-descriptions-item>
        <el-descriptions-item label="维修费用" v-if="currentOrder.repair_cost">
          ¥{{ currentOrder.repair_cost }}
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ currentOrder.created_at }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <el-dialog v-model="statusDialogVisible" title="更新工单状态" width="500px">
      <el-form :model="statusForm" label-width="100px">
        <el-form-item label="工单号">
          <el-input v-model="statusForm.order_number" disabled />
        </el-form-item>
        <el-form-item label="新状态">
          <el-select v-model="statusForm.status_id" style="width: 100%;">
            <el-option 
              v-for="s in statusList" 
              :key="s.status_id" 
              :label="s.status_name" 
              :value="s.status_id" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="维修结果" v-if="statusForm.status_id === 5">
          <el-input v-model="statusForm.repair_result" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="维修费用" v-if="statusForm.status_id === 5">
          <el-input-number v-model="statusForm.repair_cost" :min="0" :precision="2" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="statusForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="statusDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitStatus" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getAllRepairOrders, updateRepairOrderStatus } from '../../api/repair'

const loading = ref(false)
const submitting = ref(false)
const orders = ref([])
const detailVisible = ref(false)
const statusDialogVisible = ref(false)
const currentOrder = ref(null)

const filterStatus = ref(null)
const searchKeyword = ref('')

const statusList = [
  { status_id: 1, status_name: '待处理' },
  { status_id: 2, status_name: '已分配' },
  { status_id: 3, status_name: '维修中' },
  { status_id: 4, status_name: '待取件' },
  { status_id: 5, status_name: '已完成' },
  { status_id: 6, status_name: '已取消' }
]

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const statusForm = reactive({
  order_number: '',
  status_id: null,
  repair_result: '',
  repair_cost: 0,
  remark: ''
})

onMounted(() => {
  fetchOrders()
})

async function fetchOrders() {
  loading.value = true
  try {
    const res = await getAllRepairOrders({
      page: pagination.page,
      page_size: pagination.pageSize,
      status_id: filterStatus.value,
      keyword: searchKeyword.value
    })
    orders.value = res.items || []
    pagination.total = res.total || 0
  } catch (error) {
    ElMessage.error('获取工单列表失败')
  } finally {
    loading.value = false
  }
}

function showDetail(row) {
  currentOrder.value = row
  detailVisible.value = true
}

function showUpdateStatus(row) {
  currentOrder.value = row
  statusForm.order_number = row.order_number
  statusForm.status_id = row.status_id
  statusForm.repair_result = ''
  statusForm.repair_cost = 0
  statusForm.remark = ''
  statusDialogVisible.value = true
}

async function submitStatus() {
  if (!statusForm.status_id) {
    ElMessage.warning('请选择新状态')
    return
  }

  submitting.value = true
  try {
    await updateRepairOrderStatus(currentOrder.value.repair_id, statusForm)
    ElMessage.success('状态更新成功')
    statusDialogVisible.value = false
    fetchOrders()
  } catch (error) {
    ElMessage.error('更新失败')
  } finally {
    submitting.value = false
  }
}

function getStatusType(statusId) {
  const types = { 1: 'warning', 2: 'info', 3: '', 4: 'info', 5: 'success', 6: 'info' }
  return types[statusId] || ''
}
</script>

<style scoped>
.order-manage-container {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.filter-bar {
  display: flex;
  gap: 10px;
}
</style>
