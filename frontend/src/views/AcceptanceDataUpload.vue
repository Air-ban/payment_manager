<template>
  <div class="acceptance-data-upload">
    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>验收数据上传</span>
          <el-tag type="info" size="small">仅管理员可操作</el-tag>
        </div>
      </template>
      
      <el-upload
        class="upload-demo"
        drag
        action="/api/upload-acceptance-data"
        :headers="uploadHeaders"
        :before-upload="beforeUpload"
        :on-success="handleSuccess"
        :on-error="handleError"
        accept=".xlsx,.xls"
        :limit="1"
        :on-exceed="handleExceed"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将文件拖到此处，或<em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            只能上传 xlsx/xls 文件，且不超过 10MB
          </div>
        </template>
      </el-upload>
      
      <el-divider content-position="left">文件结构说明</el-divider>
      
      <div class="file-structure">
        <p>请按照以下结构准备Excel文件：</p>
        <el-table :data="fileStructureData" border style="width: 100%">
          <el-table-column prop="column" label="列" width="80" />
          <el-table-column prop="field" label="字段" width="120" />
          <el-table-column prop="description" label="说明" />
          <el-table-column prop="example" label="示例" width="150" />
        </el-table>
      </div>
      
      <el-divider content-position="left">数据处理示例</el-divider>
      
      <div class="data-example">
        <p>以下是一个简单的数据示例：</p>
        <el-table :data="exampleData" border style="width: 100%">
          <el-table-column prop="settlementPeriod" label="结算周期" width="120" />
          <el-table-column prop="project" label="项目" width="150" />
          <el-table-column prop="taskId" label="任务ID" width="120" />
          <el-table-column prop="role" label="角色" width="100" />
          <el-table-column prop="employeeName" label="人员姓名" width="120" />
          <el-table-column prop="settlementQuantity" label="结算量" width="100" />
        </el-table>
      </div>
      
      <el-divider content-position="left">上传记录</el-divider>
      
      <div class="actions-container">
        <el-button type="primary" @click="viewUploadedData" :icon="View">
          查看已上传数据
        </el-button>
        <el-button type="success" @click="refreshData" :icon="Refresh">
          刷新数据
        </el-button>
        <el-button type="warning" @click="clearUploadRecords" :icon="Delete">
          清除上传记录
        </el-button>
      </div>
      
      <div class="upload-records" v-if="uploadRecords.length > 0">
        <el-table :data="uploadRecords" border style="width: 100%">
          <el-table-column prop="filename" label="文件名" />
          <el-table-column prop="uploadTime" label="上传时间" width="180" />
          <el-table-column prop="recordsCount" label="记录数" width="100" />
          <el-table-column prop="status" label="状态" width="100">
            <template #default="scope">
              <el-tag :type="scope.row.status === 'success' ? 'success' : 'danger'">
                {{ scope.row.status === 'success' ? '成功' : '失败' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="message" label="消息" />
        </el-table>
      </div>
      
      <div v-else class="no-records">
        <el-empty description="暂无上传记录" />
      </div>
    </el-card>
    
    <!-- 查看已上传数据的对话框 -->
    <el-dialog
      v-model="dataDialogVisible"
      title="已上传的验收数据"
      width="80%"
      :before-close="handleCloseDataDialog"
    >
      <div class="data-filters">
        <el-form :inline="true" :model="filterForm" class="filter-form">
          <el-form-item label="结算周期">
            <el-select v-model="filterForm.settlementPeriod" placeholder="请选择结算周期" clearable>
              <el-option
                v-for="period in filterOptions.settlementPeriods"
                :key="period"
                :label="period"
                :value="period"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="项目">
            <el-input v-model="filterForm.project" placeholder="请输入项目名称" clearable />
          </el-form-item>
          <el-form-item label="任务ID">
            <el-input v-model="filterForm.taskId" placeholder="请输入任务ID" clearable />
          </el-form-item>
          <el-form-item label="角色">
            <el-select v-model="filterForm.role" placeholder="请选择角色" clearable>
              <el-option
                v-for="role in filterOptions.roles"
                :key="role"
                :label="role"
                :value="role"
              />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="fetchAcceptanceData">查询</el-button>
            <el-button @click="resetFilter">重置</el-button>
          </el-form-item>
        </el-form>
      </div>
      
      <div class="data-table-container">
        <el-table
          v-loading="dataLoading"
          :data="acceptanceData"
          border
          style="width: 100%"
          height="400"
        >
          <el-table-column prop="settlementPeriod" label="结算周期" width="120" />
          <el-table-column prop="project" label="项目" width="150" />
          <el-table-column prop="taskId" label="任务ID" width="120" />
          <el-table-column prop="role" label="角色" width="100" />
          <el-table-column prop="employeeName" label="人员姓名" width="120" />
          <el-table-column prop="settlementQuantity" label="结算量" width="100" />
          <el-table-column prop="createdAt" label="创建时间" width="180">
            <template #default="scope">
              {{ formatDateTime(scope.row.createdAt) }}
            </template>
          </el-table-column>
        </el-table>
        
        <div class="pagination-container">
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[10, 20, 50, 100]"
            layout="total, sizes, prev, pager, next, jumper"
            :total="totalItems"
            @size-change="handleSizeChange"
            @current-change="handleCurrentChange"
          />
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, View, Refresh, Delete } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'
import axios from 'axios'

const userStore = useUserStore()
const uploadHeaders = ref({})
const uploadRecords = ref([])

// 数据对话框相关
const dataDialogVisible = ref(false)
const dataLoading = ref(false)
const acceptanceData = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const totalItems = ref(0)

// 筛选表单
const filterForm = ref({
  settlementPeriod: '',
  project: '',
  taskId: '',
  role: ''
})

// 可用的筛选选项
const filterOptions = ref({
  settlementPeriods: [],
  roles: [],
  projects: []
})

// 文件结构数据
const fileStructureData = [
  { column: 'A列', field: '结算周期', description: '结算周期，如2023-12', example: '2023-12' },
  { column: 'B列', field: '', description: '留空', example: '' },
  { column: 'C列', field: '项目', description: '项目名称', example: '自动驾驶项目' },
  { column: 'D列', field: '任务ID', description: '任务唯一标识', example: 'TASK-001' },
  { column: 'E列', field: '角色', description: '人员角色', example: '质检员' },
  { column: 'F列', field: '人员姓名', description: '实际人员姓名', example: '张三' },
  { column: 'G列', field: '结算量', description: '结算量，浮点类型', example: '125.5' }
]

// 示例数据
const exampleData = [
  {
    settlementPeriod: '2023-12',
    project: '自动驾驶项目',
    taskId: 'TASK-001',
    role: '质检员',
    employeeName: '张三',
    settlementQuantity: '125.5'
  },
  {
    settlementPeriod: '2023-12',
    project: '自动驾驶项目',
    taskId: 'TASK-002',
    role: '标注员',
    employeeName: '李四',
    settlementQuantity: '200.0'
  },
  {
    settlementPeriod: '2023-12',
    project: '智慧城市项目',
    taskId: 'TASK-003',
    role: '质检员',
    employeeName: '王五',
    settlementQuantity: '150.75'
  }
]

// 初始化上传请求头
onMounted(() => {
  if (userStore.token) {
    uploadHeaders.value = {
      'Authorization': `Bearer ${userStore.token}`
    }
  }
  
  // 从localStorage加载上传记录
  const savedRecords = localStorage.getItem('acceptanceUploadRecords')
  if (savedRecords) {
    try {
      uploadRecords.value = JSON.parse(savedRecords)
    } catch (e) {
      console.error('加载上传记录失败:', e)
      uploadRecords.value = []
    }
  }
  
  // 获取筛选选项
  fetchFilterOptions()
})

// 上传前验证
const beforeUpload = (file) => {
  const isExcel = file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' || 
                  file.type === 'application/vnd.ms-excel'
  const isLt10M = file.size / 1024 / 1024 < 10

  if (!isExcel) {
    ElMessage.error('只能上传 Excel 文件!')
    return false
  }
  if (!isLt10M) {
    ElMessage.error('上传文件大小不能超过 10MB!')
    return false
  }
  return true
}

// 上传成功处理
const handleSuccess = (response) => {
  if (response.success) {
    ElMessage.success(response.message || '上传成功')
    // 添加到上传记录
    const newRecord = {
      filename: response.original_filename || '未知文件',
      uploadTime: new Date().toLocaleString(),
      recordsCount: response.records_count || 0,
      status: 'success',
      message: response.message || '上传成功'
    }
    uploadRecords.value.unshift(newRecord)
    // 保存到localStorage
    saveUploadRecords()
  } else {
    ElMessage.error(response.message || '上传失败')
    // 添加到上传记录
    const newRecord = {
      filename: '未知文件',
      uploadTime: new Date().toLocaleString(),
      recordsCount: 0,
      status: 'error',
      message: response.message || '上传失败'
    }
    uploadRecords.value.unshift(newRecord)
    // 保存到localStorage
    saveUploadRecords()
  }
}

// 上传失败处理
const handleError = (error) => {
  ElMessage.error('上传失败，请检查文件格式和内容')
  // 添加到上传记录
  const newRecord = {
    filename: '未知文件',
    uploadTime: new Date().toLocaleString(),
    recordsCount: 0,
    status: 'error',
    message: '上传失败，请检查文件格式和内容'
  }
  uploadRecords.value.unshift(newRecord)
  // 保存到localStorage
  saveUploadRecords()
}

// 保存上传记录到localStorage
const saveUploadRecords = () => {
  try {
    // 只保留最近20条记录
    const recordsToSave = uploadRecords.value.slice(0, 20)
    localStorage.setItem('acceptanceUploadRecords', JSON.stringify(recordsToSave))
  } catch (e) {
    console.error('保存上传记录失败:', e)
  }
}

// 清除上传记录
const clearUploadRecords = () => {
  ElMessageBox.confirm('确定要清除所有上传记录吗？此操作不可恢复。', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(() => {
    uploadRecords.value = []
    localStorage.removeItem('acceptanceUploadRecords')
    ElMessage.success('上传记录已清除')
  }).catch(() => {
    // 用户取消操作
  })
}

// 文件超出限制处理
const handleExceed = () => {
  ElMessage.warning('只能上传一个文件，请先删除已上传的文件')
}

// 查看已上传数据
const viewUploadedData = () => {
  dataDialogVisible.value = true
  fetchAcceptanceData()
}

// 获取筛选选项
const fetchFilterOptions = async () => {
  try {
    const response = await axios.get('/api/acceptance-data/filters', {
      headers: {
        'Authorization': `Bearer ${userStore.token}`
      }
    })
    if (response.data) {
      filterOptions.value = {
        settlementPeriods: response.data.settlementPeriods || [],
        roles: response.data.roles || [],
        projects: response.data.projects || []
      }
    }
  } catch (error) {
    console.error('获取筛选选项失败:', error)
    ElMessage.error('获取筛选选项失败')
  }
}

// 获取验收数据
const fetchAcceptanceData = async () => {
  dataLoading.value = true
  try {
    const params = {
      page: currentPage.value,
      size: pageSize.value,
      settlement_period: filterForm.value.settlementPeriod,
      project: filterForm.value.project,
      task_id: filterForm.value.taskId,
      role: filterForm.value.role
    }
    
    // 过滤掉空值
    Object.keys(params).forEach(key => {
      if (params[key] === '') {
        delete params[key]
      }
    })
    
    const response = await axios.get('/api/acceptance-data', {
      params,
      headers: {
        'Authorization': `Bearer ${userStore.token}`
      }
    })
    
    if (response.data && response.data.items) {
      acceptanceData.value = response.data.items
      totalItems.value = response.data.total || 0
    } else {
      acceptanceData.value = []
      totalItems.value = 0
    }
  } catch (error) {
    console.error('获取验收数据失败:', error)
    ElMessage.error('获取数据失败: ' + (error.response?.data?.detail || error.message))
    acceptanceData.value = []
    totalItems.value = 0
  } finally {
    dataLoading.value = false
  }
}

// 刷新数据
const refreshData = () => {
  fetchAcceptanceData()
}

// 重置筛选条件
const resetFilter = () => {
  filterForm.value = {
    settlementPeriod: '',
    project: '',
    taskId: '',
    role: ''
  }
  currentPage.value = 1
  fetchAcceptanceData()
}

// 处理页码变化
const handleCurrentChange = (page) => {
  currentPage.value = page
  fetchAcceptanceData()
}

// 处理每页数量变化
const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
  fetchAcceptanceData()
}

// 关闭数据对话框
const handleCloseDataDialog = () => {
  dataDialogVisible.value = false
}

// 格式化日期时间
const formatDateTime = (dateTime) => {
  if (!dateTime) return ''
  const date = new Date(dateTime)
  return date.toLocaleString()
}
</script>

<style scoped>
.acceptance-data-upload {
  padding: 20px;
}

.upload-card {
  max-width: 1000px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.upload-demo {
  margin-bottom: 20px;
}

.file-structure,
.data-example {
  margin-bottom: 20px;
}

.file-structure p,
.data-example p {
  margin-bottom: 10px;
  color: #606266;
}

.upload-records {
  margin-top: 20px;
}

.no-records {
  margin-top: 20px;
  text-align: center;
}

.actions-container {
  margin-bottom: 15px;
  display: flex;
  gap: 10px;
}

.data-filters {
  margin-bottom: 15px;
}

.filter-form {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.data-table-container {
  margin-top: 15px;
}

.pagination-container {
  margin-top: 15px;
  display: flex;
  justify-content: flex-end;
}
</style>