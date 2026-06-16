<template>
  <div>
    <el-row justify="space-between" class="mb-4">
      <div class="filter-bar">
        <el-select v-model="filter.category" placeholder="设备类型" clearable style="width: 140px" @change="load">
          <el-option label="电梯" value="elevator" />
          <el-option label="消防" value="fire" />
          <el-option label="门禁" value="access" />
          <el-option label="监控" value="monitoring" />
          <el-option label="供电" value="power" />
          <el-option label="供水" value="water" />
          <el-option label="其他" value="other" />
        </el-select>
        <el-select v-model="filter.status" placeholder="状态" clearable style="width: 140px; margin-left: 10px" @change="load">
          <el-option label="正常" value="normal" />
          <el-option label="预警" value="warning" />
          <el-option label="故障" value="fault" />
          <el-option label="维保中" value="maintenance" />
          <el-option label="已报废" value="scrapped" />
        </el-select>
        <el-select v-model="filter.community_id" placeholder="所属小区" clearable style="width: 180px; margin-left: 10px" @change="load">
          <el-option v-for="c in communities" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
      </div>
      <el-button type="primary" @click="openDialog()" :icon="Plus">新增设备</el-button>
    </el-row>

    <el-table :data="devices" border v-loading="loading">
      <el-table-column prop="device_no" label="设备编号" width="150" />
      <el-table-column prop="name" label="设备名称" min-width="140" />
      <el-table-column prop="category" label="类型" width="90">
        <template #default="{ row }"><el-tag :type="categoryType(row.category)" size="small">{{ categoryLabel(row.category) }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="location" label="位置" min-width="140" show-overflow-tooltip />
      <el-table-column prop="brand" label="品牌" width="100" />
      <el-table-column prop="maintenance_cycle_days" label="维保周期(天)" width="100" align="center" />
      <el-table-column prop="last_maintenance_date" label="最近维保" width="110">
        <template #default="{ row }">{{ formatDate(row.last_maintenance_date) }}</template>
      </el-table-column>
      <el-table-column prop="next_maintenance_date" label="下次维保" width="110">
        <template #default="{ row }">
          <span :style="{ color: isExpiring(row.next_maintenance_date) ? '#f56c6c' : '' }">
            {{ formatDate(row.next_maintenance_date) }}
            <el-tag v-if="isExpiring(row.next_maintenance_date)" type="danger" size="small" style="margin-left: 4px">即将到期</el-tag>
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{ row }"><el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="320" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" size="small" link @click="viewDetail(row)">详情</el-button>
          <el-button type="success" size="small" link @click="openMaintenanceDialog(row)">登记维保</el-button>
          <el-button type="warning" size="small" link @click="openRepairDialog(row)">一键报修</el-button>
          <el-button type="primary" size="small" link @click="openDialog(row)">编辑</el-button>
          <el-button type="danger" size="small" link @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑设备' : '新增设备'" width="700px">
      <el-form :model="form" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="设备名称"><el-input v-model="form.name" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设备类型">
              <el-select v-model="form.category" style="width: 100%">
                <el-option label="电梯" value="elevator" />
                <el-option label="消防" value="fire" />
                <el-option label="门禁" value="access" />
                <el-option label="监控" value="monitoring" />
                <el-option label="供电" value="power" />
                <el-option label="供水" value="water" />
                <el-option label="其他" value="other" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="所属小区">
              <el-select v-model="form.community_id" style="width: 100%">
                <el-option v-for="c in communities" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所在楼栋">
              <el-select v-model="form.building_id" clearable style="width: 100%">
                <el-option v-for="b in buildingList" :key="b.id" :label="b.name" :value="b.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="位置"><el-input v-model="form.location" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="品牌"><el-input v-model="form.brand" /></el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="型号"><el-input v-model="form.model" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="序列号"><el-input v-model="form.serial_no" /></el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="安装日期">
              <el-date-picker v-model="form.install_date" type="datetime" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="维保周期(天)">
              <el-input-number v-model="form.maintenance_cycle_days" :min="1" :max="365" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="最近维保">
              <el-date-picker v-model="form.last_maintenance_date" type="datetime" placeholder="选择日期" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设备状态">
              <el-select v-model="form.status" style="width: 100%">
                <el-option label="正常" value="normal" />
                <el-option label="预警" value="warning" />
                <el-option label="故障" value="fault" />
                <el-option label="维保中" value="maintenance" />
                <el-option label="已报废" value="scrapped" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="联系人"><el-input v-model="form.contact_person" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话"><el-input v-model="form.contact_phone" /></el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">提交</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="maintenanceDialogVisible" title="登记维保记录" width="600px">
      <el-form :model="maintenanceForm" label-width="100px">
        <el-form-item label="维保类型">
          <el-select v-model="maintenanceForm.maintenance_type" style="width: 100%">
            <el-option label="例行保养" value="routine" />
            <el-option label="故障维修" value="repair" />
            <el-option label="安全检查" value="inspection" />
            <el-option label="大修整改" value="overhaul" />
          </el-select>
        </el-form-item>
        <el-form-item label="维保日期">
          <el-date-picker v-model="maintenanceForm.maintenance_date" type="datetime" placeholder="选择日期时间" style="width: 100%" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="维保人员"><el-input v-model="maintenanceForm.operator" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话"><el-input v-model="maintenanceForm.operator_phone" /></el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="维保内容"><el-input v-model="maintenanceForm.content" type="textarea" :rows="3" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="处理结果"><el-input v-model="maintenanceForm.result" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="费用(元)">
              <el-input-number v-model="maintenanceForm.cost" :min="0" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注"><el-input v-model="maintenanceForm.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="maintenanceDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitMaintenance">提交</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="repairDialogVisible" title="一键报修工单" width="500px">
      <el-form :model="repairForm" label-width="100px">
        <el-form-item label="设备名称">
          <el-input v-model="currentDevice?.name" disabled />
        </el-form-item>
        <el-form-item label="报修类型">
          <el-select v-model="repairForm.category" style="width: 100%">
            <el-option label="电梯故障" value="电梯" />
            <el-option label="消防故障" value="消防" />
            <el-option label="门禁故障" value="门禁" />
            <el-option label="设备维修" value="设备维修" />
          </el-select>
        </el-form-item>
        <el-form-item label="问题描述">
          <el-input v-model="repairForm.description" type="textarea" :rows="3" placeholder="请详细描述设备故障情况" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="联系人"><el-input v-model="repairForm.reporter_name" /></el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话"><el-input v-model="repairForm.reporter_phone" /></el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="repairDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitRepair">提交报修</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="设备详情" width="900px">
      <div v-if="deviceDetail">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="设备编号">{{ deviceDetail.device.device_no }}</el-descriptions-item>
          <el-descriptions-item label="设备名称">{{ deviceDetail.device.name }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ categoryLabel(deviceDetail.device.category) }}</el-descriptions-item>
          <el-descriptions-item label="位置">{{ deviceDetail.device.location || '-' }}</el-descriptions-item>
          <el-descriptions-item label="品牌">{{ deviceDetail.device.brand || '-' }}</el-descriptions-item>
          <el-descriptions-item label="型号">{{ deviceDetail.device.model || '-' }}</el-descriptions-item>
          <el-descriptions-item label="维保周期">{{ deviceDetail.device.maintenance_cycle_days }}天</el-descriptions-item>
          <el-descriptions-item label="最近维保">{{ formatDate(deviceDetail.device.last_maintenance_date) }}</el-descriptions-item>
          <el-descriptions-item label="下次维保">
            <span :style="{ color: isExpiring(deviceDetail.device.next_maintenance_date) ? '#f56c6c' : '' }">
              {{ formatDate(deviceDetail.device.next_maintenance_date) }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusType(deviceDetail.device.status)" size="small">{{ statusLabel(deviceDetail.device.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="联系人">{{ deviceDetail.device.contact_person || '-' }}</el-descriptions-item>
          <el-descriptions-item label="电话">{{ deviceDetail.device.contact_phone || '-' }}</el-descriptions-item>
        </el-descriptions>

        <el-tabs v-model="activeTab" class="mt-4">
          <el-tab-pane label="维保记录" name="maintenance">
            <el-table :data="deviceDetail.maintenance_records" border size="small">
              <el-table-column prop="record_no" label="记录编号" width="150" />
              <el-table-column prop="maintenance_type" label="类型" width="100">
                <template #default="{ row }">{{ maintenanceTypeLabel(row.maintenance_type) }}</template>
              </el-table-column>
              <el-table-column prop="maintenance_date" label="维保时间" width="160">
                <template #default="{ row }">{{ formatDateTime(row.maintenance_date) }}</template>
              </el-table-column>
              <el-table-column prop="operator" label="维保人员" width="100" />
              <el-table-column prop="content" label="维保内容" show-overflow-tooltip />
              <el-table-column prop="result" label="结果" width="120" />
              <el-table-column prop="cost" label="费用" width="90" align="right">
                <template #default="{ row }">¥{{ row.cost }}</template>
              </el-table-column>
            </el-table>
          </el-tab-pane>
          <el-tab-pane label="关联工单" name="repairs">
            <el-table :data="deviceDetail.repair_orders" border size="small" empty-text="暂无关联工单">
              <el-table-column prop="order_no" label="工单号" width="150" />
              <el-table-column prop="category" label="类型" width="100" />
              <el-table-column prop="description" label="描述" show-overflow-tooltip />
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }"><el-tag :type="repairStatusType(row.status)" size="small">{{ repairStatusLabel(row.status) }}</el-tag></template>
              </el-table-column>
              <el-table-column prop="created_at" label="创建时间" width="160">
                <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
              </el-table-column>
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../api/request.js'

const route = useRoute()

const loading = ref(false)
const devices = ref([])
const communities = ref([])
const buildingList = ref([])
const filter = ref({ category: '', status: '', community_id: '' })

const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const form = ref({
  name: '', category: 'elevator', community_id: '', building_id: null,
  location: '', brand: '', model: '', serial_no: '',
  install_date: null, maintenance_cycle_days: 30,
  last_maintenance_date: null, status: 'normal',
  contact_person: '', contact_phone: '', remark: ''
})

const maintenanceDialogVisible = ref(false)
const currentDevice = ref(null)
const maintenanceForm = ref({
  maintenance_type: 'routine', maintenance_date: new Date(),
  operator: '', operator_phone: '', content: '', result: '', cost: 0, remark: ''
})

const repairDialogVisible = ref(false)
const repairForm = ref({
  community_id: '', device_id: '', category: '', description: '',
  reporter_name: '', reporter_phone: ''
})

const detailDialogVisible = ref(false)
const deviceDetail = ref(null)
const activeTab = ref('maintenance')

function categoryLabel(c) {
  return { elevator: '电梯', fire: '消防', access: '门禁', monitoring: '监控', power: '供电', water: '供水', other: '其他' }[c] || c
}
function categoryType(c) {
  return { elevator: 'primary', fire: 'danger', access: 'success', monitoring: 'warning', power: 'info', water: '', other: 'info' }[c] || ''
}
function statusLabel(s) {
  return { normal: '正常', warning: '预警', fault: '故障', maintenance: '维保中', scrapped: '已报废' }[s] || s
}
function statusType(s) {
  return { normal: 'success', warning: 'warning', fault: 'danger', maintenance: 'primary', scrapped: 'info' }[s] || ''
}
function maintenanceTypeLabel(t) {
  return { routine: '例行保养', repair: '故障维修', inspection: '安全检查', overhaul: '大修整改' }[t] || t
}
function repairStatusLabel(s) {
  return { pending: '待处理', assigned: '已派单', processing: '处理中', completed: '已完成', closed: '已关闭' }[s] || s
}
function repairStatusType(s) {
  return { pending: 'danger', assigned: 'warning', processing: 'primary', completed: 'success', closed: 'info' }[s] || ''
}

function formatDate(d) {
  if (!d) return '-'
  const dt = new Date(d)
  return dt.toLocaleDateString()
}
function formatDateTime(d) {
  if (!d) return '-'
  const dt = new Date(d)
  return dt.toLocaleString()
}
function isExpiring(d) {
  if (!d) return false
  const now = new Date()
  const threshold = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000)
  return new Date(d) <= threshold
}

async function load() {
  loading.value = true
  const params = {}
  if (filter.value.category) params.category = filter.value.category
  if (filter.value.status) params.status = filter.value.status
  if (filter.value.community_id) params.community_id = filter.value.community_id
  devices.value = await request.get('/devices', { params })
  loading.value = false
}

function resetForm() {
  form.value = {
    name: '', category: 'elevator', community_id: '', building_id: null,
    location: '', brand: '', model: '', serial_no: '',
    install_date: null, maintenance_cycle_days: 30,
    last_maintenance_date: null, status: 'normal',
    contact_person: '', contact_phone: '', remark: ''
  }
}

function openDialog(row) {
  resetForm()
  if (row) {
    isEdit.value = true
    editId.value = row.id
    Object.assign(form.value, row)
  } else {
    isEdit.value = false
    editId.value = null
  }
  dialogVisible.value = true
}

async function submitForm() {
  if (!form.value.name || !form.value.category || !form.value.community_id) {
    ElMessage.warning('请填写必填项')
    return
  }
  if (isEdit.value) {
    await request.put(`/devices/${editId.value}`, form.value)
    ElMessage.success('更新成功')
  } else {
    await request.post('/devices', form.value)
    ElMessage.success('新增成功')
  }
  dialogVisible.value = false
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除设备「${row.name}」吗？`, '提示', { type: 'warning' })
  await request.delete(`/devices/${row.id}`)
  ElMessage.success('删除成功')
  load()
}

function openMaintenanceDialog(row) {
  currentDevice.value = row
  maintenanceForm.value = {
    maintenance_type: 'routine', maintenance_date: new Date(),
    operator: row.contact_person || '', operator_phone: row.contact_phone || '',
    content: '', result: '', cost: 0, remark: ''
  }
  maintenanceDialogVisible.value = true
}

async function submitMaintenance() {
  if (!maintenanceForm.value.content) {
    ElMessage.warning('请填写维保内容')
    return
  }
  await request.post(`/devices/${currentDevice.value.id}/maintenance`, maintenanceForm.value)
  ElMessage.success('维保记录已登记')
  maintenanceDialogVisible.value = false
  load()
}

function openRepairDialog(row) {
  currentDevice.value = row
  repairForm.value = {
    community_id: row.community_id,
    device_id: row.id,
    category: categoryLabel(row.category) + '故障',
    description: '',
    reporter_name: row.contact_person || '',
    reporter_phone: row.contact_phone || ''
  }
  repairDialogVisible.value = true
}

async function submitRepair() {
  if (!repairForm.value.description) {
    ElMessage.warning('请填写问题描述')
    return
  }
  await request.post('/repairs', repairForm.value)
  ElMessage.success('报修工单已创建')
  repairDialogVisible.value = false
  load()
}

async function viewDetail(row) {
  deviceDetail.value = await request.get(`/devices/${row.id}/detail`)
  detailDialogVisible.value = true
}

watch(() => form.value.community_id, async (v) => {
  if (v) buildingList.value = await request.get(`/communities/${v}/buildings`)
})

onMounted(async () => {
  communities.value = await request.get('/communities')
  await load()
  const deviceId = route.query.deviceId
  if (deviceId) {
    await nextTick()
    const device = devices.value.find(d => d.id === parseInt(deviceId))
    if (device) {
      viewDetail(device)
    }
  }
})
</script>

<style scoped>
.filter-bar { display: flex; align-items: center; }
.mt-4 { margin-top: 16px; }
.mb-4 { margin-bottom: 16px; }
</style>
