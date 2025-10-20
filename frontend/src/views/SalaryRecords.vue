<template>
  <div class="salary-records">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>薪资记录</span>
          <div class="header-actions">
            <el-select v-model="queryParams.period" placeholder="选择结算周期" style="width: 150px; margin-right: 10px;">
              <el-option label="全部" value="" />
              <el-option v-for="period in periods" :key="period" :label="period" :value="period" />
            </el-select>
            <el-select v-model="queryParams.department" placeholder="选择部门" style="width: 150px; margin-right: 10px;">
              <el-option label="全部" value="" />
              <el-option v-for="dept in departments" :key="dept.id" :label="dept.name" :value="dept.name" />
            </el-select>
            <el-input
              v-model="queryParams.employee_name"
              placeholder="搜索员工姓名"
              style="width: 200px; margin-right: 10px;"
              clearable
            />
            <el-button type="primary" @click="handleSearch">搜索</el-button>
            <el-button @click="handleReset">重置</el-button>
          </div>
        </div>
      </template>
      
      <el-table 
        :data="records" 
        style="width: 100%" 
        v-loading="loading"
        @selection-change="handleSelectionChange">
        <el-table-column 
          type="selection" 
          width="55" 
          v-if="userStore.userInfo?.role === 'admin'" />
        <el-table-column type="expand">
          <template #default="{ row }">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="任务ID">{{ row.task_id }}</el-descriptions-item>
              <el-descriptions-item label="结算量">{{ row.settlement_quantity }}</el-descriptions-item>
              <el-descriptions-item label="积分">{{ row.unit_price || '-' }}</el-descriptions-item>
              <el-descriptions-item label="积分结算比例">{{ row.settlement_ratio }}%</el-descriptions-item>
              <el-descriptions-item label="最终积分">{{ row.final_points }}</el-descriptions-item>
              <el-descriptions-item label="计算状态">
                <el-tag :type="row.calculation_status === 'completed' ? 'success' : 'warning'" size="small">
                  {{ row.calculation_status === 'completed' ? '已计算' : '待计算' }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="质量扣分">{{ row.quality_deduction }}</el-descriptions-item>
              <el-descriptions-item label="培训天数">{{ row.training_days }}</el-descriptions-item>
              <el-descriptions-item label="培训单价">¥{{ row.training_unit_price }}</el-descriptions-item>
              <el-descriptions-item label="培训评分">{{ row.training_score }}</el-descriptions-item>
              <el-descriptions-item label="培训结算">¥{{ row.training_settlement }}</el-descriptions-item>
              <el-descriptions-item label="附加金额">¥{{ row.additional_amount }}</el-descriptions-item>
            </el-descriptions>
          </template>
        </el-table-column>
        
        <el-table-column prop="period" label="结算周期" width="120" />
        <el-table-column prop="department" label="部门" width="120" />
        <el-table-column prop="project" label="项目" />
        <el-table-column prop="role" label="角色" width="80" />
        <el-table-column prop="employee_name" label="员工姓名" width="100" />
        <el-table-column prop="employee_level" label="人员等级" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="getLevelColor(row.employee_level)">
              {{ row.employee_level }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="final_points" label="最终积分" width="100" />
        <el-table-column prop="final_salary" label="最终薪资" width="120">
          <template #default="{ row }">
            <span style="color: #f56c6c; font-weight: bold;">¥{{ row.final_salary }}</span>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right" v-if="userStore.userInfo?.role === 'admin'">
          <template #default="{ row }">
            <el-button type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination">
        <div class="pagination-left" v-if="userStore.userInfo?.role === 'admin'">
          <el-button 
            type="danger" 
            :disabled="selectedRecords.length === 0"
            @click="handleBulkDelete"
            style="margin-right: 20px;">
            批量删除 ({{ selectedRecords.length }})
          </el-button>
        </div>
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
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../utils/api'
import { useUserStore } from '../stores/user'

const loading = ref(false)
const records = ref([])
const periods = ref([])
const departments = ref([])
const userStore = useUserStore()
const selectedRecords = ref([])

const queryParams = reactive({
  period: '',
  employee_name: '',
  department: ''
})

const pagination = reactive({
  current: 1,
  pageSize: 10,
  total: 0
})

const loadRecords = async () => {
  loading.value = true
  try {
    const response = await api.get('/salary-records', {
      params: {
        ...queryParams,
        page: pagination.current,
        page_size: pagination.pageSize
      }
    })
    records.value = response.data.items || response.data
    pagination.total = response.data.total || response.data.length
  } catch (error) {
    console.error('加载薪资记录失败:', error)
    ElMessage.error('加载薪资记录失败: ' + (error.response?.data?.detail || '请稍后重试'))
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

const loadDepartments = async () => {
  try {
    const response = await api.get('/departments')
    departments.value = response.data
  } catch (error) {
    console.error('加载部门失败:', error)
    ElMessage.error('加载部门失败: ' + (error.response?.data?.detail || '请稍后重试'))
  }
}

const handleSearch = () => {
  pagination.current = 1
  loadRecords()
}

const handleReset = () => {
  queryParams.period = ''
  queryParams.employee_name = ''
  queryParams.department = ''
  handleSearch()
}

const handleSizeChange = (size) => {
  pagination.pageSize = size
  loadRecords()
}

const handleCurrentChange = (page) => {
  pagination.current = page
  loadRecords()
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

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除员工 "${row.employee_name}" 在 "${row.project}" 项目的薪资记录吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    loading.value = true
    await api.delete(`/salary-records/${row.id}`)
    ElMessage.success('薪资记录删除成功')
    loadRecords() // 重新加载数据
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除薪资记录失败:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || '请稍后重试'))
    }
  } finally {
    loading.value = false
  }
}

const handleSelectionChange = (selection) => {
  selectedRecords.value = selection
}

const handleBulkDelete = async () => {
  if (selectedRecords.value.length === 0) {
    ElMessage.warning('请选择要删除的薪资记录')
    return
  }

  try {
    const recordIds = selectedRecords.value.map(record => record.id)
    const employeeNames = selectedRecords.value.map(record => record.employee_name)
    const uniqueNames = [...new Set(employeeNames)]
    
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedRecords.value.length} 条薪资记录吗？\n\n涉及员工：${uniqueNames.slice(0, 5).join('、')}${uniqueNames.length > 5 ? '等' : ''}`,
      '确认批量删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    loading.value = true
    await api.post('/salary-records/bulk-delete', recordIds)
    ElMessage.success(`成功删除 ${selectedRecords.value.length} 条薪资记录`)
    selectedRecords.value = [] // 清空选择
    loadRecords() // 重新加载数据
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除薪资记录失败:', error)
      ElMessage.error('批量删除失败: ' + (error.response?.data?.detail || '请稍后重试'))
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadRecords()
  loadPeriods()
  loadDepartments()
})
</script>

<style scoped>
.salary-records {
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

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination-left {
  flex: 1;
}

.el-pagination {
  flex: none;
}
</style>