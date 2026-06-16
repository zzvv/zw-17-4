<template>
  <div v-if="data">
    <el-row :gutter="16">
      <el-col :span="6" v-for="item in statCards" :key="item.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :style="{ color: item.color }">{{ item.value }}</div>
          <div class="stat-label">{{ item.label }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="mt-4">
      <el-col :span="12">
        <el-card>
          <template #header>月度收入趋势</template>
          <div ref="revenueChart" style="height: 280px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>账单状态分布</template>
          <div ref="billChart" style="height: 280px"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="mt-4">
      <el-col :span="12">
        <el-card>
          <template #header>最新公告</template>
          <el-table :data="data.announcements" size="small" :show-header="false">
            <el-table-column prop="title" label="标题" />
            <el-table-column prop="created_at" label="时间" width="140">
              <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>最新报修</template>
          <el-table :data="data.recent_repairs" size="small">
            <el-table-column prop="order_no" label="工单号" width="140" />
            <el-table-column prop="category" label="类型" width="80" />
            <el-table-column prop="status" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="repairStatusType(row.status)" size="small">{{ repairStatusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="mt-4" v-if="data.expiring_devices && data.expiring_devices.length">
      <el-col :span="24">
        <el-card>
          <template #header>
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon style="color: #f56c6c"><Warning /></el-icon>
              <span style="color: #f56c6c; font-weight: 600;">维保到期提醒（7天内）</span>
            </div>
          </template>
          <el-table :data="data.expiring_devices" size="small">
            <el-table-column prop="device_no" label="设备编号" width="150" />
            <el-table-column prop="name" label="设备名称" min-width="140" />
            <el-table-column prop="category" label="类型" width="90">
              <template #default="{ row }"><el-tag size="small">{{ deviceCategoryLabel(row.category) }}</el-tag></template>
            </el-table-column>
            <el-table-column prop="location" label="位置" min-width="140" show-overflow-tooltip />
            <el-table-column prop="last_maintenance_date" label="最近维保" width="120">
              <template #default="{ row }">{{ formatDate(row.last_maintenance_date) }}</template>
            </el-table-column>
            <el-table-column prop="next_maintenance_date" label="到期日期" width="140">
              <template #default="{ row }">
                <el-tag type="danger" size="small">{{ formatDate(row.next_maintenance_date) }}（剩余{{ daysLeft(row.next_maintenance_date) }}天）</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="120">
              <template #default="{ row }">
                <el-button type="primary" size="small" link @click="goToDevices">去处理</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { Warning } from '@element-plus/icons-vue'
import request from '../api/request.js'

const router = useRouter()

const data = ref(null)
const revenueChart = ref()
const billChart = ref()
let rChart, bChart

const statCards = computed(() => {
  if (!data.value) return []
  const s = data.value.stats
  return [
    { label: '管理小区', value: s.total_communities, color: '#409eff' },
    { label: '房屋总数', value: s.total_houses, color: '#67c23a' },
    { label: '设备总数', value: s.total_devices || 0, color: '#909399' },
    { label: '待缴账单', value: s.unpaid_bills, color: '#e6a23c' },
    { label: '待处理报修', value: s.pending_repairs, color: '#f56c6c' },
    { label: '维保即将到期', value: s.expiring_maintenance || 0, color: '#e6a23c' },
    { label: '故障设备', value: s.fault_devices || 0, color: '#f56c6c' },
  ]
})

function formatDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleDateString()
}
function repairStatusType(s) {
  const map = { pending: 'danger', assigned: 'warning', processing: 'primary', completed: 'success', closed: 'info' }
  return map[s] || ''
}
function repairStatusLabel(s) {
  const map = { pending: '待处理', assigned: '已派单', processing: '处理中', completed: '已完成', closed: '已关闭' }
  return map[s] || s
}
function deviceCategoryLabel(c) {
  const map = { elevator: '电梯', fire: '消防', access: '门禁', monitoring: '监控', power: '供电', water: '供水', other: '其他' }
  return map[c] || c
}
function daysLeft(d) {
  if (!d) return 0
  const now = new Date()
  const target = new Date(d)
  const diff = Math.ceil((target - now) / (24 * 60 * 60 * 1000))
  return diff >= 0 ? diff : 0
}
function goToDevices() {
  router.push('/devices')
}

function initCharts() {
  if (!data.value) return
  if (rChart) rChart.dispose()
  if (bChart) bChart.dispose()

  rChart = echarts.init(revenueChart.value)
  rChart.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: data.value.monthly_revenue.map(m => m.month) },
    yAxis: { type: 'value' },
    series: [{
      type: 'bar', data: data.value.monthly_revenue.map(m => m.revenue),
      itemStyle: { color: '#67c23a' }, barWidth: '50%'
    }]
  })

  bChart = echarts.init(billChart.value)
  bChart.setOption({
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [{
      type: 'pie', radius: ['40%', '70%'],
      data: data.value.bill_stats.map(b => ({
        name: b.status === 'unpaid' ? '待缴' : b.status === 'paid' ? '已缴' : '逾期',
        value: b.count
      })),
      label: { formatter: '{b}: {c} ({d}%)' }
    }]
  })
}

async function load() {
  data.value = await request.get('/dashboard')
  setTimeout(initCharts, 100)
}

onMounted(() => {
  load()
  window.addEventListener('resize', () => { rChart?.resize(); bChart?.resize() })
})
onUnmounted(() => { rChart?.dispose(); bChart?.dispose() })
</script>

<style scoped>
.stat-card { text-align: center; }
.stat-value { font-size: 32px; font-weight: bold; margin-bottom: 4px; }
.stat-label { font-size: 13px; color: #999; }
.mt-4 { margin-top: 16px; }
</style>
