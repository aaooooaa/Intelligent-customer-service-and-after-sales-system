<template>
  <div class="dashboard-container">
    <el-row :gutter="20">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #409EFF;">
            <el-icon :size="30"><User /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.userCount }}</div>
            <div class="stat-label">用户总数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #67C23A;">
            <el-icon :size="30"><Goods /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.productCount }}</div>
            <div class="stat-label">产品总数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #E6A23C;">
            <el-icon :size="30"><Ticket /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.orderCount }}</div>
            <div class="stat-label">维修单总数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: #F56C6C;">
            <el-icon :size="30"><Warning /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.pendingOrderCount }}</div>
            <div class="stat-label">待处理工单</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>工单状态分布</span>
          </template>
          <div class="chart-container">
            <div v-if="statusDistribution.length === 0" class="chart-empty">暂无工单数据</div>
            <div v-else class="bar-chart">
              <div 
                v-for="item in statusDistribution" 
                :key="item.status_id" 
                class="bar-row"
              >
                <span class="bar-label">{{ item.status_name }}</span>
                <div class="bar-track">
                  <div 
                    class="bar-fill" 
                    :style="{ 
                      width: maxCount > 0 ? (item.count / maxCount * 100) + '%' : '0%',
                      background: barColors[item.status_id] || '#409EFF'
                    }"
                  ></div>
                </div>
                <span class="bar-count">{{ item.count }}单</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>最近工单</span>
          </template>
          <el-table :data="recentOrders" stripe>
            <el-table-column prop="order_number" label="工单号" width="150" />
            <el-table-column prop="username" label="用户" />
            <el-table-column prop="product_name" label="产品" show-overflow-tooltip />
            <el-table-column prop="status_name" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status_id)">{{ row.status_name }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { User, Goods, Ticket, Warning } from '@element-plus/icons-vue'
import { getStatistics } from '../../api/statistics'

const stats = ref({
  userCount: 0,
  productCount: 0,
  orderCount: 0,
  pendingOrderCount: 0
})

const recentOrders = ref([])
const statusDistribution = ref([])

const barColors = {
  1: '#E6A23C',  // 待处理
  2: '#409EFF',  // 已分配
  3: '#909399',  // 维修中
  4: '#67C23A',  // 待取件
  5: '#67C23A',  // 已完成
  6: '#F56C6C'   // 已取消
}

const maxCount = computed(() => {
  if (statusDistribution.value.length === 0) return 1
  return Math.max(...statusDistribution.value.map(i => i.count), 1)
})

onMounted(async () => {
  await fetchStatistics()
})

async function fetchStatistics() {
  try {
    const res = await getStatistics()
    stats.value = res
    recentOrders.value = res.recent_orders || []
    statusDistribution.value = res.statusDistribution || []
  } catch (error) {
    console.error('获取统计数据失败', error)
  }
}

function getStatusType(statusId) {
  const types = { 1: 'warning', 2: 'info', 3: '', 4: 'info', 5: 'success', 6: 'info' }
  return types[statusId] || ''
}
</script>

<style scoped>
.dashboard-container {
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

.chart-container {
  min-height: 250px;
}

.chart-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 250px;
  color: #999;
  font-size: 14px;
}

.bar-chart {
  padding: 10px 0;
}

.bar-row {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
}

.bar-label {
  width: 70px;
  font-size: 13px;
  color: #666;
  text-align: right;
  padding-right: 12px;
  flex-shrink: 0;
}

.bar-track {
  flex: 1;
  height: 22px;
  background: #f0f0f0;
  border-radius: 4px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.6s ease;
  min-width: 2px;
}

.bar-count {
  width: 50px;
  font-size: 13px;
  color: #333;
  font-weight: 500;
  padding-left: 10px;
  flex-shrink: 0;
}
</style>
