<template>
  <div class="data-matching">
    <div class="page-header">
      <h1>查询匹配</h1>
      <p>作业人员数据与验收数据的匹配对比分析</p>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-cards">
      <el-card class="stat-card">
        <div class="stat-content">
          <div class="stat-value">{{ statistics.totalMatches }}</div>
          <div class="stat-label">总匹配数</div>
        </div>
        <el-icon class="stat-icon"><Connection /></el-icon>
      </el-card>
      <el-card class="stat-card acceptance-higher">
        <div class="stat-content">
          <div class="stat-value">{{ statistics.acceptanceHigherCount }}</div>
          <div class="stat-label">验收量多于框要素数</div>
        </div>
        <el-icon class="stat-icon"><TrendCharts /></el-icon>
      </el-card>
      <el-card class="stat-card worker-higher">
        <div class="stat-content">
          <div class="stat-value">{{ statistics.workerHigherCount }}</div>
          <div class="stat-label">框要素数多于验收量</div>
        </div>
        <el-icon class="stat-icon"><TrendCharts /></el-icon>
      </el-card>
      <el-card class="stat-card equal-count">
        <div class="stat-content">
          <div class="stat-value">{{ statistics.equalCount }}</div>
          <div class="stat-label">验收量等于框要素数</div>
        </div>
        <el-icon class="stat-icon"><Check /></el-icon>
      </el-card>
      <el-card class="stat-card">
        <div class="stat-content">
          <div class="stat-value">{{ statistics.averageDifference }}</div>
          <div class="stat-label">平均差值</div>
        </div>
        <el-icon class="stat-icon"><DataLine /></el-icon>
      </el-card>
    </div>

    <!-- 筛选条件 -->
    <el-card class="filter-card">
      <template #header>
        <span>筛选条件</span>
      </template>
      <el-form :model="filters" :inline="true" class="filter-form">
        <el-form-item label="结算周期">
          <el-select
            v-model="filters.settlement_period"
            placeholder="请选择结算周期"
            clearable
            multiple
            collapse-tags
            collapse-tags-tooltip
            style="width: 200px"
            filterable
          >
            <el-option
              v-for="period in (filterOptions.settlementPeriods || [])"
              :key="period"
              :label="period"
              :value="period"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="角色">
          <el-select
            v-model="filters.role"
            placeholder="请选择角色"
            clearable
            multiple
            collapse-tags
            collapse-tags-tooltip
            style="width: 180px"
          >
            <el-option
              v-for="role in filterOptions.roles"
              :key="role"
              :label="role"
              :value="role"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="项目">
          <el-select
            v-model="filters.project"
            placeholder="请选择项目"
            clearable
            multiple
            collapse-tags
            collapse-tags-tooltip
            style="width: 250px"
            filterable
          >
            <el-option
              v-for="project in filterOptions.projects"
              :key="project"
              :label="project"
              :value="project"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="产线">
          <el-select
            v-model="filters.production_line"
            placeholder="请选择产线"
            clearable
            multiple
            collapse-tags
            collapse-tags-tooltip
            style="width: 250px"
            filterable
          >
            <el-option
              v-for="line in filterOptions.productionLines"
              :key="line"
              :label="line"
              :value="line"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="对比结果">
          <el-select
            v-model="filters.comparison_result"
            placeholder="请选择对比结果"
            clearable
            style="width: 150px"
          >
            <el-option label="完全匹配" value="equal" />
            <el-option label="框要素数多于验收量" value="worker_higher" />
            <el-option label="验收量多于框要素数" value="acceptance_higher" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>



    <!-- 匹配结果表格 -->
    <el-card class="result-card">
      <template #header>
        <div class="card-header">
          <span>匹配结果</span>
          <div class="header-actions">
            <el-button
              type="success"
              size="small"
              @click="exportToExcel"
              :disabled="loading || matchedData.length === 0"
            >
              <el-icon><Download /></el-icon>
              导出Excel
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        :data="matchedData"
        v-loading="loading"
        stripe
        border
        style="width: 100%"
      >
        <el-table-column type="expand">
          <template #default="props">
            <div class="expand-content">
              <el-descriptions :column="2" border>
                <el-descriptions-item label="结算周期">
                  {{ props.row.acceptanceData.settlementPeriod }}
                </el-descriptions-item>
                <el-descriptions-item label="项目">
                  {{ props.row.acceptanceData.project }}
                </el-descriptions-item>
                <el-descriptions-item label="任务ID">
                  {{ props.row.acceptanceData.taskId }}
                </el-descriptions-item>
                <el-descriptions-item label="产线">
                  {{ props.row.workerData.productionLine }}
                </el-descriptions-item>
                <el-descriptions-item label="作业员">
                  {{ props.row.workerData.worker }}
                </el-descriptions-item>
                <el-descriptions-item label="任务编码">
                  {{ props.row.workerData.taskCode }}
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="验收数据" prop="acceptanceData.employeeName" width="120" />
        <el-table-column label="角色" prop="acceptanceData.role" width="100" />
        <el-table-column label="结算量" prop="acceptanceData.settlementQuantity" width="120">
          <template #default="scope">
            <span class="quantity-value">{{ scope.row.acceptanceData.settlementQuantity }}</span>
          </template>
        </el-table-column>
        <el-table-column label="作业员" prop="workerData.worker" width="120" />
        <el-table-column label="框要素数" prop="workerData.boxElements" width="120">
          <template #default="scope">
            <span class="quantity-value">{{ scope.row.workerData.boxElements || 0 }}</span>
          </template>
        </el-table-column>
        <el-table-column label="差值" prop="comparison.difference" width="100">
          <template #default="scope">
            <el-tag
              :type="getDifferenceType(scope.row.comparison.difference, scope.row.comparison.acceptanceHigher)"
              size="small"
            >
              {{ scope.row.comparison.difference }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="对比结果" prop="comparison.result" width="120">
          <template #default="scope">
            <el-tag
              :type="getResultType(scope.row.comparison.acceptanceHigher, scope.row.comparison.difference)"
              size="small"
            >
              {{ scope.row.comparison.result }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="scope">
            <el-button
              type="primary"
              size="small"
              @click="viewDetail(scope.row)"
            >
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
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
    </el-card>

    <!-- 详情对话框 -->
    <el-dialog
      v-model="detailDialog.visible"
      title="详细对比信息"
      width="80%"
    >
      <div v-if="detailDialog.data" class="detail-content">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-card title="验收数据">
              <template #header>
                <span>验收数据</span>
              </template>
              <el-descriptions :column="1" border>
                <el-descriptions-item label="结算周期">
                  {{ detailDialog.data.acceptanceData.settlementPeriod }}
                </el-descriptions-item>
                <el-descriptions-item label="项目">
                  {{ detailDialog.data.acceptanceData.project }}
                </el-descriptions-item>
                <el-descriptions-item label="任务ID">
                  {{ detailDialog.data.acceptanceData.taskId }}
                </el-descriptions-item>
                <el-descriptions-item label="角色">
                  {{ detailDialog.data.acceptanceData.role }}
                </el-descriptions-item>
                <el-descriptions-item label="人员姓名">
                  {{ detailDialog.data.acceptanceData.employeeName }}
                </el-descriptions-item>
                <el-descriptions-item label="结算量">
                  {{ detailDialog.data.acceptanceData.settlementQuantity }}
                </el-descriptions-item>
              </el-descriptions>
            </el-card>
          </el-col>
          <el-col :span="12">
            <el-card>
              <template #header>
                <span>作业人员数据</span>
              </template>
              <el-descriptions :column="1" border>
                <el-descriptions-item label="任务编码">
                  {{ detailDialog.data.workerData.taskCode }}
                </el-descriptions-item>
                <el-descriptions-item label="项目ID">
                  {{ detailDialog.data.workerData.projectId }}
                </el-descriptions-item>
                <el-descriptions-item label="产线名称">
                  {{ detailDialog.data.workerData.productionLine }}
                </el-descriptions-item>
                <el-descriptions-item label="框要素数">
                  {{ detailDialog.data.workerData.boxElements || 0 }}
                </el-descriptions-item>
                <el-descriptions-item label="作业员">
                  {{ detailDialog.data.workerData.worker }}
                </el-descriptions-item>
              </el-descriptions>
            </el-card>
          </el-col>
        </el-row>
        <el-row style="margin-top: 20px;">
          <el-col :span="24">
            <el-card>
              <template #header>
                <span>对比结果</span>
              </template>
              <el-descriptions :column="3" border>
                <el-descriptions-item label="差值">
                  <el-tag :type="getDifferenceType(detailDialog.data.comparison.difference, detailDialog.data.comparison.acceptanceHigher)">
                    {{ detailDialog.data.comparison.difference }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="对比结果">
                  <el-tag :type="getResultType(detailDialog.data.comparison.acceptanceHigher)">
                    {{ detailDialog.data.comparison.result }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="数据匹配">
                  <el-tag :type="detailDialog.data.comparison.difference === 0 ? 'success' : 'danger'" size="small">
                    {{ detailDialog.data.comparison.difference === 0 ? '完全匹配' : '存在差异' }}
                  </el-tag>
                </el-descriptions-item>
              </el-descriptions>
            </el-card>
          </el-col>
        </el-row>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Connection, TrendCharts, DataLine, Search, Refresh, Download, Check
} from '@element-plus/icons-vue'
import { dataMatchingApi, dataMatchingFiltersApi, dataMatchingStatisticsApi, dataMatchingExportApi } from '../api/dataMatching'

// 筛选条件
const filters = ref({
  role: [],
  project: [],
  production_line: [],
  settlement_period: [],
  comparison_result: ''
})

// 筛选选项
const filterOptions = ref({
  roles: [],
  projects: [],
  settlementPeriods: [],
  productionLines: []
})

// 分页信息
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 统计信息
const statistics = ref({
  totalMatches: 0,
  acceptanceHigherCount: 0,
  workerHigherCount: 0,
  equalCount: 0,
  averageDifference: 0
})

// 匹配数据
const matchedData = ref([])
const loading = ref(false)

// 详情对话框
const detailDialog = reactive({
  visible: false,
  data: null
})

// 获取筛选选项
const getFilterOptions = async () => {
  try {
    const response = await dataMatchingFiltersApi()
    if (response.data) {
      filterOptions.value = response.data
    }
  } catch (error) {
    console.error('获取筛选选项失败:', error)
    ElMessage.error('获取筛选选项失败')
  }
}

// 获取统计数据
const getStatistics = async () => {
  try {
    const response = await dataMatchingStatisticsApi({
      role: filters.value.role.length > 0 ? filters.value.role.join(',') : undefined,
      project: filters.value.project.length > 0 ? filters.value.project.join(',') : undefined,
      production_line: filters.value.production_line.length > 0 ? filters.value.production_line.join(',') : undefined,
      settlement_period: filters.value.settlement_period.length > 0 ? filters.value.settlement_period.join(',') : undefined,
      comparison_result: filters.value.comparison_result
    })
    statistics.value = response.data
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

// 获取匹配数据
const getMatchingData = async () => {
  loading.value = true
  try {
    const params = {
      role: filters.value.role.length > 0 ? filters.value.role.join(',') : undefined,
      project: filters.value.project.length > 0 ? filters.value.project.join(',') : undefined,
      production_line: filters.value.production_line.length > 0 ? filters.value.production_line.join(',') : undefined,
      settlement_period: filters.value.settlement_period.length > 0 ? filters.value.settlement_period.join(',') : undefined,
      comparison_result: filters.value.comparison_result,
      page: pagination.page,
      size: pagination.size
    }

    const response = await dataMatchingApi(params)
    matchedData.value = response.data.items
    pagination.total = response.data.total
  } catch (error) {
    console.error('获取匹配数据失败:', error)
    ElMessage.error('获取匹配数据失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  pagination.page = 1
  getMatchingData()
  getStatistics()
}

// 重置
const handleReset = () => {
  filters.value.role = []
  filters.value.project = []
  filters.value.production_line = []
  filters.value.settlement_period = []
  filters.value.comparison_result = ''
  pagination.page = 1
  getMatchingData()
  getStatistics()
}


// 分页大小变化
const handleSizeChange = (size) => {
  pagination.size = size
  pagination.page = 1
  getMatchingData()
}

// 当前页变化
const handleCurrentChange = (page) => {
  pagination.page = page
  getMatchingData()
}

// 查看详情
const viewDetail = (row) => {
  detailDialog.data = row
  detailDialog.visible = true
}

// 获取差值类型
const getDifferenceType = (difference, acceptanceHigher) => {
  if (difference === 0) return 'success'  // 差值为0用绿色
  return 'danger'  // 有差值用红色
}

// 获取结果类型
const getResultType = (acceptanceHigher, difference = null) => {
  if (difference === 0) return 'success'  // 差值为0用绿色
  if (acceptanceHigher === undefined) return 'success'  // 差值为0用绿色
  return 'danger'  // 有差值用红色
}

// 导出Excel
const exportToExcel = async () => {
  try {
    ElMessage.info('正在准备导出数据...')

    // 构建导出参数
    const exportParams = {
      role: filters.value.role.length > 0 ? filters.value.role.join(',') : undefined,
      project: filters.value.project.length > 0 ? filters.value.project.join(',') : undefined,
      production_line: filters.value.production_line.length > 0 ? filters.value.production_line.join(',') : undefined,
      settlement_period: filters.value.settlement_period.length > 0 ? filters.value.settlement_period.join(',') : undefined,
      comparison_result: filters.value.comparison_result
    }

    const response = await dataMatchingExportApi(exportParams)

    // 创建下载链接
    const blob = new Blob([response.data], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    })

    // 从响应头获取文件名，如果没有则使用默认名称
    const contentDisposition = response.headers['content-disposition']
    let filename = '数据匹配结果导出.xlsx'

    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/)
      if (filenameMatch && filenameMatch[1]) {
        filename = filenameMatch[1].replace(/['"]/g, '')
      }
    }

    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()

    // 清理
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)

    ElMessage.success('导出成功！')
  } catch (error) {
    console.error('导出失败:', error)
    ElMessage.error('导出失败，请重试')
  }
}

// 页面加载时初始化
onMounted(() => {
  getFilterOptions()
  getMatchingData()
  getStatistics()
})
</script>

<style scoped>
.data-matching {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  margin: 0 0 8px 0;
  font-size: 24px;
  color: #303133;
}

.page-header p {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

@media (min-width: 1200px) {
  .stats-cards {
    grid-template-columns: repeat(5, 1fr);
  }
}

.stat-card {
  position: relative;
  overflow: hidden;
}

.stat-card.acceptance-higher :deep(.el-card__body) {
  border-left: 4px solid #f56c6c;  /* 红色表示验收量多 */
}

.stat-card.worker-higher :deep(.el-card__body) {
  border-left: 4px solid #f56c6c;  /* 红色表示框要素数多 */
}

.stat-card.equal-count :deep(.el-card__body) {
  border-left: 4px solid #67c23a;  /* 绿色表示相等 */
}

.stat-content {
  position: relative;
  z-index: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.stat-icon {
  position: absolute;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 40px;
  color: #dcdfe6;
  opacity: 0.8;
}

.filter-card,
.result-card {
  margin-bottom: 20px;
}

.filter-form {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.expand-content {
  padding: 20px;
}

.quantity-value {
  font-weight: bold;
  color: #409eff;
}

.pagination-wrapper {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.detail-content {
  max-height: 60vh;
  overflow-y: auto;
}
</style>