<template>
  <div class="data-management">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>数据管理</span>
          <el-tag type="warning" size="small">仅管理员可操作</el-tag>
        </div>
      </template>

      <!-- 数据统计卡片 -->
      <div class="stats-container">
        <h3>数据统计概览</h3>
        <el-row :gutter="20">
          <el-col :span="8" v-for="stat in dataStats" :key="stat.data_type">
            <el-card class="stat-card" :body-style="{ padding: '20px' }">
              <div class="stat-header">
                <span class="stat-title">{{ stat.table_name }}</span>
                <el-tag :type="getStatTagType(stat.total_records)" size="small">
                  {{ stat.total_records.toLocaleString() }} 条
                </el-tag>
              </div>
              <div class="stat-content">
                <div class="stat-item">
                  <span class="stat-label">最早记录:</span>
                  <span class="stat-value">{{ stat.oldest_record || '无' }}</span>
                </div>
                <div class="stat-item">
                  <span class="stat-label">最新记录:</span>
                  <span class="stat-value">{{ stat.newest_record || '无' }}</span>
                </div>
                <div class="stat-item">
                  <span class="stat-label">关联文件:</span>
                  <span class="stat-value">{{ stat.file_count }} 个</span>
                </div>
              </div>
              <div class="stat-actions">
                <el-button
                  size="small"
                  type="primary"
                  @click="viewRecords(stat.data_type, stat.table_name)"
                >
                  查看记录
                </el-button>
                <el-button
                  size="small"
                  type="danger"
                  @click="clearAllData(stat.data_type, stat.table_name)"
                  :disabled="stat.total_records === 0"
                >
                  清空数据
                </el-button>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </div>

      <el-divider />

      <!-- 数据记录管理 -->
      <div class="records-container" v-if="showRecords">
        <div class="records-header">
          <h3>{{ currentTableName }} - 数据记录</h3>
          <div class="records-actions">
            <el-button
              type="danger"
              :disabled="selectedRecords.length === 0"
              @click="batchDeleteRecords"
              :loading="deleting"
            >
              批量删除 ({{ selectedRecords.length }})
            </el-button>
            <el-button @click="closeRecords">关闭</el-button>
          </div>
        </div>

        <!-- 数据表格 -->
        <el-table
          :data="records"
          style="width: 100%"
          v-loading="loading"
          @selection-change="handleSelectionChange"
          max-height="500"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="id" label="ID" width="80" />

          <!-- 动态列根据数据类型显示 -->
          <template v-if="currentDataType === 'salary_records'">
            <el-table-column prop="period" label="结算周期" width="120" />
            <el-table-column prop="department" label="部门" width="120" />
            <el-table-column prop="project" label="项目" width="150" />
            <el-table-column prop="employeeName" label="员工姓名" width="120" />
            <el-table-column prop="finalSalary" label="最终薪资" width="120">
              <template #default="{ row }">
                ¥{{ row.finalSalary?.toFixed(2) || '0.00' }}
              </template>
            </el-table-column>
          </template>

          <template v-else-if="currentDataType === 'projects'">
            <el-table-column prop="period" label="结算周期" width="120" />
            <el-table-column prop="firstLevelProject" label="一级项目" width="150" />
            <el-table-column prop="workItemName" label="作业项名称" width="150" />
            <el-table-column prop="client" label="甲方" width="120" />
            <el-table-column prop="role" label="角色" width="80" />
            <el-table-column prop="unitPrice" label="积分单价" width="100">
              <template #default="{ row }">
                {{ row.unitPrice || 0 }}
              </template>
            </el-table-column>
          </template>

          <template v-else-if="currentDataType === 'customer_task_records'">
            <el-table-column prop="taskCode" label="任务编码" width="150" />
            <el-table-column prop="projectId" label="项目ID" width="120" />
            <el-table-column prop="productionLine" label="产线" width="150" />
            <el-table-column prop="sampleCount" label="样本数" width="100" />
            <el-table-column prop="roleName" label="角色" width="100" />
            <el-table-column prop="worker" label="作业员" width="120" />
          </template>

          <template v-else-if="currentDataType === 'acceptance_data'">
            <el-table-column prop="settlementPeriod" label="结算周期" width="120" />
            <el-table-column prop="project" label="项目" width="150" />
            <el-table-column prop="taskId" label="任务ID" width="120" />
            <el-table-column prop="role" label="角色" width="80" />
            <el-table-column prop="employeeName" label="员工姓名" width="120" />
            <el-table-column prop="settlementQuantity" label="结算量" width="100" />
          </template>

          <template v-else-if="currentDataType === 'company_settlement_data'">
            <el-table-column prop="settlementPeriod" label="结算周期" width="120" />
            <el-table-column prop="department" label="部门" width="120" />
            <el-table-column prop="productionLine" label="产线" width="150" />
            <el-table-column prop="projectId" label="项目ID" width="120" />
            <el-table-column prop="role" label="角色" width="80" />
            <el-table-column prop="employeeName" label="员工姓名" width="120" />
            <el-table-column prop="settlementQuantity" label="结算量" width="100" />
          </template>

          <template v-else-if="currentDataType === 'customer_settlement_cycle'">
            <el-table-column prop="projectId" label="项目ID" width="120" />
            <el-table-column prop="productionLine" label="产线" width="150" />
            <el-table-column prop="month" label="月份" width="80" />
            <el-table-column prop="dataType" label="数据类型" width="100">
              <template #default="{ row }">
                <el-tag :type="row.dataType === '生产' ? 'primary' : 'success'">
                  {{ row.dataType }}
                </el-tag>
              </template>
            </el-table-column>
          </template>

          <el-table-column prop="createdAt" label="创建时间" width="180">
            <template #default="{ row }">
              {{ formatDateTime(row.createdAt) }}
            </template>
          </el-table-column>
        </el-table>

        <!-- 分页 -->
        <div class="pagination-container">
          <el-pagination
            v-model:current-page="pagination.page"
            v-model:page-size="pagination.size"
            :page-sizes="[10, 20, 50, 100]"
            :total="pagination.total"
            layout="total, sizes, prev, pager, next, jumper"
            @size-change="handleSizeChange"
            @current-change="handleCurrentChange"
          />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { dataManagementApi } from '../utils/api'

// 响应式数据
const loading = ref(false)
const deleting = ref(false)
const showRecords = ref(false)
const dataStats = ref([])
const records = ref([])
const selectedRecords = ref([])
const currentDataType = ref('')
const currentTableName = ref('')

// 分页
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 获取统计数据标签类型
const getStatTagType = (count) => {
  if (count === 0) return 'info'
  if (count < 100) return 'success'
  if (count < 1000) return 'warning'
  return 'danger'
}

// 格式化日期时间
const formatDateTime = (dateTime) => {
  if (!dateTime) return '-'
  return new Date(dateTime).toLocaleString('zh-CN')
}

// 加载数据统计
const loadStats = async () => {
  loading.value = true
  try {
    const response = await dataManagementApi.getStats('') // 获取所有数据类型的统计
    if (response.data && response.data.stats) {
      dataStats.value = response.data.stats
    }
  } catch (error) {
    console.error('获取数据统计失败:', error)
    ElMessage.error('获取数据统计失败')
  } finally {
    loading.value = false
  }
}

// 查看记录
const viewRecords = async (dataType, tableName) => {
  currentDataType.value = dataType
  currentTableName.value = tableName
  showRecords.value = true
  pagination.page = 1
  await loadRecords()
}

// 关闭记录视图
const closeRecords = () => {
  showRecords.value = false
  records.value = []
  selectedRecords.value = []
}

// 加载记录数据
const loadRecords = async () => {
  loading.value = true
  try {
    const params = {
      data_type: currentDataType.value,
      page: pagination.page,
      size: pagination.size
    }

    const response = await dataManagementApi.getRecords(params)
    if (response.data) {
      records.value = response.data.items || []
      pagination.total = response.data.total || 0
    }
  } catch (error) {
    console.error('获取记录失败:', error)
    ElMessage.error('获取记录失败')
  } finally {
    loading.value = false
  }
}

// 处理选择变化
const handleSelectionChange = (selection) => {
  selectedRecords.value = selection
}

// 批量删除记录
const batchDeleteRecords = async () => {
  if (selectedRecords.value.length === 0) {
    ElMessage.warning('请选择要删除的记录')
    return
  }

  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedRecords.value.length} 条记录吗？此操作不可恢复。`,
      '批量删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    deleting.value = true
    const recordIds = selectedRecords.value.map(record => record.id)

    const response = await dataManagementApi.batchDelete(currentDataType.value, recordIds)
    if (response.data) {
      ElMessage.success(response.data.message)
      await loadRecords() // 重新加载记录
      await loadStats() // 重新加载统计
      selectedRecords.value = []
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error('批量删除失败')
    }
  } finally {
    deleting.value = false
  }
}

// 清空所有数据
const clearAllData = async (dataType, tableName) => {
  try {
    await ElMessageBox.confirm(
      `确定要清空【${tableName}】的所有数据吗？此操作不可恢复，请谨慎操作！`,
      '清空数据确认',
      {
        confirmButtonText: '确定清空',
        cancelButtonText: '取消',
        type: 'error',
        dangerouslyUseHTMLString: true
      }
    )

    loading.value = true
    const response = await dataManagementApi.clearAll(dataType)
    if (response.data) {
      ElMessage.success(response.data.message)
      await loadStats() // 重新加载统计

      // 如果当前正在查看该数据类型的记录，关闭记录视图
      if (currentDataType.value === dataType) {
        closeRecords()
      }
    }
  } catch (error) {
    if (error !== 'cancel') {
      console.error('清空数据失败:', error)
      ElMessage.error('清空数据失败')
    }
  } finally {
    loading.value = false
  }
}

// 分页大小改变
const handleSizeChange = (size) => {
  pagination.size = size
  pagination.page = 1
  loadRecords()
}

// 当前页改变
const handleCurrentChange = (page) => {
  pagination.page = page
  loadRecords()
}

// 初始化
onMounted(() => {
  loadStats()
})
</script>

<style scoped>
.data-management {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stats-container {
  margin-bottom: 20px;
}

.stats-container h3 {
  margin-bottom: 20px;
  color: #303133;
}

.stat-card {
  margin-bottom: 20px;
  transition: all 0.3s ease;
}

.stat-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  transform: translateY(-2px);
}

.stat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.stat-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.stat-content {
  margin-bottom: 15px;
}

.stat-item {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 14px;
}

.stat-label {
  color: #909399;
}

.stat-value {
  color: #606266;
  font-weight: 500;
}

.stat-actions {
  display: flex;
  gap: 10px;
}

.records-container {
  margin-top: 20px;
}

.records-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.records-header h3 {
  margin: 0;
  color: #303133;
}

.records-actions {
  display: flex;
  gap: 10px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}
</style>