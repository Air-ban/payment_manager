<template>
  <div class="pending-records">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>待处理薪资记录</span>
          <div class="header-actions">
            <el-select v-model="queryParams.period" placeholder="选择结算周期" style="width: 150px; margin-right: 10px;">
              <el-option label="全部" value="" />
              <el-option v-for="period in periods" :key="period" :label="period" :value="period" />
            </el-select>
            <el-button type="primary" @click="handleSearch">搜索</el-button>
            <el-button type="success" @click="handleRecalculate" :loading="recalculating">重新计算</el-button>
          </div>
        </div>
      </template>
      
      <el-alert
        v-if="statusData.missing_projects && statusData.missing_projects.length > 0"
        title="缺失项目数据"
        type="warning"
        :closable="false"
        style="margin-bottom: 20px;"
      >
        <div>以下项目缺少积分，需要管理员补充：</div>
        <el-tag 
          v-for="project in statusData.missing_projects" 
          :key="project"
          type="warning" 
          style="margin-right: 10px; margin-top: 10px;"
        >
          {{ project }}
        </el-tag>
      </el-alert>
      
      <div class="status-summary">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-statistic title="待处理记录总数" :value="statusData.total_pending" />
          </el-col>
          <el-col :span="8">
            <el-statistic title="已计算记录数" :value="statusData.total_completed" />
          </el-col>
          <el-col :span="8">
            <el-statistic title="缺失项目数" :value="statusData.missing_projects_count" />
          </el-col>
        </el-row>
      </div>
      
      <el-divider />
      
      <el-table :data="pendingRecords" style="width: 100%" v-loading="loading">
        <el-table-column prop="period" label="结算周期" width="120" />
        <el-table-column prop="department" label="部门" width="120" />
        <el-table-column prop="project" label="项目" />
        <el-table-column prop="employee_name" label="员工姓名" width="100" />
        <el-table-column prop="employee_level" label="人员等级" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="getLevelColor(row.employee_level)">
              {{ row.employee_level }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="settlement_quantity" label="结算量" width="100" />
        <el-table-column prop="unit_price" label="积分" width="100">
          <template #default="{ row }">
            {{ row.unit_price || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="final_points" label="最终积分" width="100">
          <template #default="{ row }">
            <el-tag :type="row.calculation_status === 'completed' ? 'success' : 'warning'" size="small">
              {{ row.final_points }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.calculation_status === 'completed' ? 'success' : 'warning'" size="small">
              {{ row.calculation_status === 'completed' ? '已计算' : '待计算' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.current"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../utils/api'

const loading = ref(false)
const recalculating = ref(false)
const pendingRecords = ref([])
const periods = ref([])
const statusData = ref({
  total_pending: 0,
  total_completed: 0,
  missing_projects: [],
  missing_projects_count: 0
})

const queryParams = reactive({
  period: ''
})

const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0
})

const loadPendingRecords = async () => {
  loading.value = true
  try {
    const response = await api.get('/pending-records-status', {
      params: {
        period: queryParams.period
      }
    })
    
    statusData.value = {
      total_pending: response.data.pending_records || 0,
      total_completed: response.data.completed_records || 0,
      missing_projects: response.data.missing_projects || [],
      missing_projects_count: response.data.missing_projects ? response.data.missing_projects.length : 0
    }
    
    pendingRecords.value = response.data.items || []
    pagination.total = pendingRecords.value.length
  } catch (error) {
    console.error('加载待处理记录失败:', error)
    ElMessage.error('加载待处理记录失败: ' + (error.response?.data?.detail || '请稍后重试'))
  } finally {
    loading.value = false
  }
}

const loadPeriods = async () => {
  try {
    const response = await api.get('/salary-records/periods')
    periods.value = response.data
  } catch (error) {
    console.error('加载结算周期失败:', error)
    ElMessage.error('加载结算周期失败: ' + (error.response?.data?.detail || '请稍后重试'))
  }
}

const handleSearch = () => {
  pagination.current = 1
  loadPendingRecords()
}

const handleRecalculate = async () => {
  if (!queryParams.period) {
    ElMessage.warning('请先选择结算周期')
    return
  }
  
  recalculating.value = true
  try {
    const response = await api.post('/recalculate-pending-records', {
      period: queryParams.period
    })
    
    ElMessage.success(`重新计算完成，共处理 ${response.data.recalculated_records} 条记录`)
    loadPendingRecords()
  } catch (error) {
    console.error('重新计算失败:', error)
    ElMessage.error('重新计算失败: ' + (error.response?.data?.detail || '请稍后重试'))
  } finally {
    recalculating.value = false
  }
}

const handleSizeChange = (size) => {
  pagination.pageSize = size
  loadPendingRecords()
}

const handleCurrentChange = (page) => {
  pagination.current = page
  loadPendingRecords()
}

const formatDate = (dateString) => {
  return new Date(dateString).toLocaleString('zh-CN')
}

const getLevelColor = (level) => {
  const colors = {
    'P1': 'info',
    'P2': 'success',
    'P3': 'warning',
    'P4': 'danger',
    'P5': '',
    'P6': 'primary'
  }
  return colors[level] || 'info'
}

onMounted(() => {
  loadPendingRecords()
  loadPeriods()
})
</script>

<style scoped>
.pending-records {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  align-items: center;
}

.status-summary {
  margin-bottom: 20px;
}

.pagination {
  margin-top: 20px;
  text-align: center;
}
</style>