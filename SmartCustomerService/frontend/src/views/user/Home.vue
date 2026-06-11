<template>
  <div class="home-container">
    <el-row :gutter="20">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #409EFF;">
            <el-icon :size="30"><Goods /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.productCount }}</div>
            <div class="stat-label">绑定产品</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #67C23A;">
            <el-icon :size="30"><CircleCheck /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.inWarrantyCount }}</div>
            <div class="stat-label">在保产品</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #E6A23C;">
            <el-icon :size="30"><Ticket /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.repairOrderCount }}</div>
            <div class="stat-label">维修单</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #F56C6C;">
            <el-icon :size="30"><Warning /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.pendingRepairCount }}</div>
            <div class="stat-label">待处理</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-card class="quick-actions">
      <template #header>
        <span>快捷操作</span>
      </template>
      <el-row :gutter="20">
        <el-col :span="6">
          <div class="action-item" @click="$router.push('/user/bind-product')">
            <el-icon :size="40" color="#409EFF"><Link /></el-icon>
            <p>绑定产品</p>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="action-item" @click="$router.push('/user/chat')">
            <el-icon :size="40" color="#67C23A"><ChatDotRound /></el-icon>
            <p>在线咨询</p>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="action-item" @click="$router.push('/user/repair-orders')">
            <el-icon :size="40" color="#E6A23C"><Ticket /></el-icon>
            <p>维修进度</p>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="action-item" @click="$router.push('/user/products')">
            <el-icon :size="40" color="#F56C6C"><Goods /></el-icon>
            <p>查看产品</p>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <el-card class="recent-orders">
      <template #header>
        <span>最近维修单</span>
      </template>
      <el-table :data="recentOrders" stripe>
        <el-table-column prop="order_number" label="工单号" width="180" />
        <el-table-column prop="product_name" label="产品" />
        <el-table-column prop="fault_type" label="故障类型" width="120" />
        <el-table-column prop="status_name" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status_id)">{{ row.status_name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getMyProducts } from '../../api/binding'
import { getMyRepairOrders } from '../../api/repair'
import { getUserStatistics } from '../../api/statistics'
import { Goods, CircleCheck, Ticket, Warning, Link, ChatDotRound } from '@element-plus/icons-vue'

const stats = ref({
  productCount: 0,
  inWarrantyCount: 0,
  repairOrderCount: 0,
  pendingRepairCount: 0
})

const recentOrders = ref([])

onMounted(async () => {
  await fetchStatistics()
  await fetchRecentOrders()
})

async function fetchStatistics() {
  try {
    const res = await getUserStatistics()
    stats.value = res
  } catch (error) {
    console.error('获取统计失败', error)
  }
}

async function fetchRecentOrders() {
  try {
    const res = await getMyRepairOrders({ limit: 5 })
    recentOrders.value = res.items || []
  } catch (error) {
    console.error('获取维修单失败', error)
  }
}

function getStatusType(statusId) {
  const types = { 1: 'warning', 2: 'info', 3: '', 4: 'info', 5: 'success', 6: 'info' }
  return types[statusId] || ''
}
</script>

<style scoped>
.home-container {
  padding: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 20px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.1);
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  margin-right: 20px;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #333;
}

.stat-label {
  color: #999;
  margin-top: 5px;
}

.quick-actions {
  margin-top: 20px;
}

.action-item {
  text-align: center;
  padding: 20px;
  cursor: pointer;
  border-radius: 8px;
  transition: background 0.3s;
}

.action-item:hover {
  background: #f5f5f5;
}

.action-item p {
  margin-top: 10px;
  color: #666;
}

.recent-orders {
  margin-top: 20px;
}
</style>
