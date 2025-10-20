<template>
  <div class="customer-data">
    <div class="page-header">
      <h1>客户数据管理</h1>
      <el-breadcrumb separator="/">
        <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item>客户数据管理</el-breadcrumb-item>
      </el-breadcrumb>
    </div>

    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>数据上传</span>
        </div>
      </template>

      <el-upload
        ref="uploadRef"
        class="upload-demo"
        drag
        :action="uploadUrl"
        :headers="uploadHeaders"
        :before-upload="beforeUpload"
        :on-success="onUploadSuccess"
        :on-error="onUploadError"
        :show-file-list="false"
        accept=".xlsx,.xls"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将Excel文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            只能上传 xlsx/xls 文件，且文件大小不超过 100MB
          </div>
        </template>
      </el-upload>
    </el-card>

    <el-card class="files-card">
      <template #header>
        <div class="card-header">
          <span>已上传文件</span>
          <el-button type="primary" size="small" @click="refreshFiles">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <el-table :data="uploadedFiles" style="width: 100%" v-loading="filesLoading">
        <el-table-column prop="original_filename" label="文件名" min-width="200" />
        <el-table-column prop="file_size" label="文件大小" width="120">
          <template #default="scope">
            {{ formatFileSize(scope.row.file_size) }}
          </template>
        </el-table-column>
        <el-table-column prop="record_count" label="记录数量" width="120" />
        <el-table-column prop="upload_time" label="上传时间" width="180">
          <template #default="scope">
            {{ formatDateTime(scope.row.upload_time) }}
          </template>
        </el-table-column>
        <el-table-column prop="processed" label="处理状态" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.processed ? 'success' : 'warning'">
              {{ scope.row.processed ? '已处理' : '处理中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="scope">
            <el-button
              type="primary"
              size="small"
              @click="viewRecords(scope.row.id)"
            >
              查看记录
            </el-button>
            <el-button
              type="danger"
              size="small"
              @click="deleteFile(scope.row)"
              v-if="userInfo.role === 'admin'"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 统计信息对话框 -->
    <el-dialog
      v-model="statsDialogVisible"
      title="数据统计"
      width="80%"
      :close-on-click-modal="false"
    >
      <div v-loading="statsLoading">
        <div class="stats-summary">
          <el-row :gutter="20">
            <el-col :span="5">
              <el-statistic title="总记录数" :value="stats.total_records" />
            </el-col>
            <el-col :span="5">
              <el-statistic title="总样本数" :value="stats.total_samples" />
            </el-col>
            <el-col :span="5">
              <el-statistic title="总作业工时" :value="stats.total_work_hours" :precision="2" />
            </el-col>
            <el-col :span="5">
              <el-statistic title="验收通过" :value="stats.passed_count" suffix="条">
                <template #title>
                  <el-tag type="success" size="small">验收通过</el-tag>
                </template>
              </el-statistic>
            </el-col>
            <el-col :span="4">
              <el-statistic title="验收未通过" :value="stats.failed_count" suffix="条">
                <template #title>
                  <el-tag type="danger" size="small">验收未通过</el-tag>
                </template>
              </el-statistic>
            </el-col>
          </el-row>
          <el-row style="margin-top: 20px;">
            <el-col :span="24" style="text-align: center;">
              <el-statistic title="验收通过率" :value="stats.pass_rate" suffix="%">
                <template #prefix>
                  <el-icon :size="20" :color="stats.pass_rate >= 80 ? '#67C23A' : stats.pass_rate >= 60 ? '#E6A23C' : '#F56C6C'">
                    <CircleCheck />
                  </el-icon>
                </template>
              </el-statistic>
            </el-col>
          </el-row>
        </div>

        <div class="stats-charts" style="margin-top: 30px;">
          <el-row :gutter="20">
            <el-col :span="12">
              <h3>产线统计</h3>
              <el-table :data="stats.production_line_stats" style="width: 100%">
                <el-table-column prop="production_line" label="产线名称" />
                <el-table-column prop="record_count" label="记录数" width="80" />
                <el-table-column prop="total_samples" label="样本数" width="80" />
                <el-table-column prop="total_hours" label="工时" width="80" :precision="2" />
              </el-table>
            </el-col>
            <el-col :span="12">
              <h3>角色统计</h3>
              <el-table :data="stats.role_stats" style="width: 100%">
                <el-table-column prop="role_name" label="角色名称" />
                <el-table-column prop="record_count" label="记录数" width="80" />
                <el-table-column prop="total_samples" label="样本数" width="80" />
              </el-table>
            </el-col>
          </el-row>
        </div>
      </div>

      <template #footer>
        <el-button @click="statsDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 任务记录对话框 -->
    <el-dialog
      v-model="recordsDialogVisible"
      title="任务记录详情"
      width="90%"
      :close-on-click-modal="false"
    >
      <div class="records-filters">
        <el-form :inline="true" :model="recordsFilter">
          <el-form-item label="任务编码">
            <el-input v-model="recordsFilter.task_code" placeholder="输入任务编码关键词" clearable style="width: 180px" />
          </el-form-item>
          <el-form-item label="项目ID">
            <el-input v-model="recordsFilter.project_id" placeholder="输入项目ID" clearable style="width: 120px" />
          </el-form-item>
          <el-form-item label="产线名称">
            <el-select
              v-model="recordsFilter.production_line"
              placeholder="选择产线"
              clearable
              filterable
              style="width: 160px"
            >
              <el-option
                v-for="line in productionLines"
                :key="line"
                :label="line"
                :value="line"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="作业员">
            <el-select
              v-model="recordsFilter.worker"
              placeholder="选择作业员"
              clearable
              filterable
              style="width: 140px"
            >
              <el-option
                v-for="worker in workers"
                :key="worker"
                :label="worker"
                :value="worker"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="验收状态">
            <el-select
              v-model="recordsFilter.acceptance_status"
              placeholder="选择验收状态"
              clearable
              style="width: 120px"
            >
              <el-option label="已通过" value="passed" />
              <el-option label="未通过" value="failed" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="searchRecords">查询</el-button>
            <el-button @click="getStats(selectedFileId)">统计</el-button>
            <el-button @click="resetFilters">重置</el-button>
          </el-form-item>
        </el-form>
      </div>

      <el-table
        :data="taskRecords"
        style="width: 100%"
        v-loading="recordsLoading"
        height="500"
        :default-sort="{ prop: 'created_at', order: 'descending' }"
        stripe
        border
      >
        <el-table-column prop="task_code" label="任务编码" width="200" />
        <el-table-column prop="project_id" label="项目ID" width="120" />
        <el-table-column prop="production_line" label="产线名称" width="180" />
        <el-table-column prop="sample_count" label="样本数" width="100" />
        <el-table-column prop="role_name" label="角色名称" width="100" />
        <el-table-column prop="invalid_sample_count" label="无效样本数" width="120" />
        <el-table-column prop="no_object_sample_count" label="无对象样本数" width="120" />
        <el-table-column prop="point_elements" label="点要素数" width="100" />
        <el-table-column prop="line_elements" label="线要素数" width="100" />
        <el-table-column prop="box_elements" label="框要素数" width="100" />
        <el-table-column prop="work_hours" label="作业工时" width="100" :precision="2" />
        <el-table-column prop="qc_hours" label="质检工时" width="100" :precision="2" />
        <el-table-column prop="worker" label="作业员" width="120" />
        <el-table-column prop="acceptance_pass_count" label="验收状态" width="120">
          <template #default="scope">
            <el-tag
              :type="scope.row.acceptance_pass_count >= 1 ? 'success' : 'danger'"
              size="small"
            >
              {{ scope.row.acceptance_pass_count >= 1 ? '已通过' : '未通过' }}
            </el-tag>
            <div style="font-size: 12px; color: #909399; margin-top: 2px;">
              通过次数: {{ scope.row.acceptance_pass_count }}
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="scope">
            {{ formatDateTime(scope.row.created_at) }}
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper">
        <div class="pagination-info">
          <span>显示第 {{ (currentPage - 1) * pageSize + 1 }} - {{ Math.min(currentPage * pageSize, totalRecords) }} 条，共 {{ totalRecords }} 条记录</span>
        </div>
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[20, 50, 100, 200, 500]"
          :total="totalRecords"
          layout="sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>

      <template #footer>
        <el-button @click="recordsDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Refresh, CircleCheck } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'
import api from '../utils/api'

const userStore = useUserStore()
const { userInfo } = userStore

// 响应式数据
const uploadRef = ref()
const uploadedFiles = ref([])
const filesLoading = ref(false)
const taskRecords = ref([])
const recordsLoading = ref(false)
const statsLoading = ref(false)
const statsDialogVisible = ref(false)
const recordsDialogVisible = ref(false)
const selectedFileId = ref(null)

// 统计数据
const stats = reactive({
  total_records: 0,
  total_samples: 0,
  total_work_hours: 0,
  total_qc_hours: 0,
  production_line_stats: [],
  role_stats: []
})

// 分页数据
const currentPage = ref(1)
const pageSize = ref(50)
const totalRecords = ref(0)

// 记录过滤条件
const recordsFilter = reactive({
  task_code: '',
  project_id: '',
  production_line: '',
  worker: '',
  acceptance_status: ''
})

// 选项列表
const productionLines = ref([])
const workers = ref([])

// 上传配置
const uploadUrl = '/api/upload-customer-data'
const uploadHeaders = computed(() => ({
  'Authorization': `Bearer ${userStore.token}`
}))

// 格式化文件大小
const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

// 格式化日期时间
const formatDateTime = (dateTimeStr) => {
  if (!dateTimeStr) return ''
  const date = new Date(dateTimeStr)
  return date.toLocaleString('zh-CN')
}

// 上传前检查
const beforeUpload = (file) => {
  const isExcel = file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' ||
                  file.type === 'application/vnd.ms-excel'
  const isLt100M = file.size / 1024 / 1024 < 100

  if (!isExcel) {
    ElMessage.error('只能上传 Excel 文件!')
    return false
  }
  if (!isLt100M) {
    ElMessage.error('文件大小不能超过 100MB!')
    return false
  }
  return true
}

// 上传成功
const onUploadSuccess = (response) => {
  if (response.success) {
    ElMessage.success(response.message)
    refreshFiles()
  } else {
    ElMessage.error(response.message || '上传失败')
  }
}

// 上传失败
const onUploadError = (error) => {
  ElMessage.error('上传失败: ' + (error.message || '未知错误'))
}

// 获取产线列表
const getProductionLines = async () => {
  try {
    const response = await api.get('/production-lines')
    productionLines.value = response.data.production_lines || []
  } catch (error) {
    ElMessage.error('获取产线列表失败: ' + (error.response?.data?.detail || error.message))
  }
}

// 获取作业员列表
const getWorkers = async () => {
  try {
    const response = await api.get('/workers')
    workers.value = response.data.workers || []
  } catch (error) {
    ElMessage.error('获取作业员列表失败: ' + (error.response?.data?.detail || error.message))
  }
}

// 获取上传文件列表
const getUploadedFiles = async () => {
  try {
    filesLoading.value = true
    const response = await api.get('/uploaded-files')
    uploadedFiles.value = response.data
  } catch (error) {
    ElMessage.error('获取文件列表失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    filesLoading.value = false
  }
}

// 刷新文件列表
const refreshFiles = () => {
  getUploadedFiles()
}

// 查看记录
const viewRecords = async (fileId) => {
  selectedFileId.value = fileId
  recordsDialogVisible.value = true
  await getTaskRecords(fileId)
}

// 获取任务记录
const getTaskRecords = async (fileId) => {
  try {
    recordsLoading.value = true

    // 过滤掉空值的参数
    const filteredParams = {}
    if (fileId) filteredParams.file_id = fileId
    if (recordsFilter.task_code) filteredParams.task_code = recordsFilter.task_code
    if (recordsFilter.project_id) filteredParams.project_id = recordsFilter.project_id
    if (recordsFilter.production_line) filteredParams.production_line = recordsFilter.production_line
    if (recordsFilter.worker) filteredParams.worker = recordsFilter.worker
    if (recordsFilter.acceptance_status) filteredParams.acceptance_status = recordsFilter.acceptance_status

    const params = {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value,
      ...filteredParams
    }

    const response = await api.get('/customer-task-records', { params })

    // 处理新的API响应格式
    taskRecords.value = response.data.records || []
    totalRecords.value = response.data.total || 0

    // 调试信息（可以注释掉）
    // console.log(`获取到 ${taskRecords.value.length} 条记录，总共 ${totalRecords.value} 条`)
  } catch (error) {
    ElMessage.error('获取记录失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    recordsLoading.value = false
  }
}

// 获取统计信息
const getStats = async (fileId) => {
  try {
    statsLoading.value = true
    const params = fileId ? { file_id: fileId } : {}
    const response = await api.get('/customer-task-records/stats', { params })

    Object.assign(stats, response.data)
    statsDialogVisible.value = true
  } catch (error) {
    ElMessage.error('获取统计信息失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    statsLoading.value = false
  }
}

// 搜索记录
const searchRecords = () => {
  currentPage.value = 1
  getTaskRecords(selectedFileId.value)
}

// 重置过滤条件
const resetFilters = () => {
  recordsFilter.task_code = ''
  recordsFilter.project_id = ''
  recordsFilter.production_line = ''
  recordsFilter.worker = ''
  recordsFilter.acceptance_status = ''
  currentPage.value = 1
  getTaskRecords(selectedFileId.value)
}

// 分页处理
const handleSizeChange = (newSize) => {
  pageSize.value = newSize
  currentPage.value = 1
  getTaskRecords(selectedFileId.value)
}

const handleCurrentChange = (newPage) => {
  currentPage.value = newPage
  getTaskRecords(selectedFileId.value)
}

// 删除文件
const deleteFile = async (file) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除文件 "${file.original_filename}" 吗？此操作不可恢复！`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await api.delete(`/uploaded-files/${file.id}`)
    ElMessage.success('文件删除成功')
    refreshFiles()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// 组件挂载时获取数据
onMounted(() => {
  getUploadedFiles()
  getProductionLines()
  getWorkers()
})
</script>

<style scoped>
.customer-data {
  padding: 20px;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h1 {
  margin: 0 0 10px 0;
  font-size: 24px;
  color: #303133;
}

.upload-card {
  margin-bottom: 20px;
}

.files-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.upload-demo {
  width: 100%;
}

.el-upload__tip {
  color: #909399;
  font-size: 12px;
}

.stats-summary {
  margin-bottom: 20px;
}

.stats-charts h3 {
  margin: 0 0 15px 0;
  font-size: 16px;
  color: #303133;
}

.records-filters {
  margin-bottom: 20px;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.pagination-wrapper {
  margin-top: 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.pagination-info {
  text-align: center;
  color: #606266;
  font-size: 14px;
}
</style>