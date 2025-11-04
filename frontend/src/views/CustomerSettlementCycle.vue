<template>
  <div class="customer-settlement-cycle">
    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>客户结算周期上传</span>
          <el-tag type="info" size="small">仅管理员和负责人可操作</el-tag>
        </div>
      </template>
      
      <el-upload
        class="upload-demo"
        drag
        action="/api/upload-customer-settlement-cycle"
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
        <p>请按照以下结构准备Excel文件（必须包含"生产"和"验收"两个sheet）：</p>
        <el-alert
          title="重要提示"
          type="warning"
          :closable="false"
          style="margin-bottom: 15px;"
        >
          <p>1. Excel文件必须包含两个sheet，名称分别为"生产"和"验收"</p>
          <p>2. 两个sheet的数据结构相同，都包含A、B、C三列</p>
          <p>3. A列：项目ID（不能为空）</p>
          <p>4. B列：产线名称</p>
          <p>5. C列：月份</p>
        </el-alert>
        
        <el-table :data="fileStructureData" border style="width: 100%">
          <el-table-column prop="column" label="列" width="80" />
          <el-table-column prop="field" label="字段" width="120" />
          <el-table-column prop="description" label="说明" />
          <el-table-column prop="example" label="示例" width="150" />
        </el-table>
      </div>
      
      <el-divider content-position="left">数据处理示例</el-divider>
      
      <div class="data-example">
        <p>以下是一个简单的数据示例（生产sheet和验收sheet结构相同）：</p>
        <el-table :data="exampleData" border style="width: 100%">
          <el-table-column prop="projectId" label="项目ID (A列)" width="150" />
          <el-table-column prop="productionLine" label="产线 (B列)" width="150" />
          <el-table-column prop="month" label="月份 (C列)" width="120" />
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
      title="已上传的客户结算周期数据"
      width="90%"
      :before-close="handleCloseDataDialog"
    >
      <div class="data-filters">
        <el-form :model="filterForm" class="filter-form">
          <el-row :gutter="20">
            <el-col :span="6">
              <el-form-item label="项目ID">
                <el-input v-model="filterForm.projectId" placeholder="请输入项目ID" clearable style="width: 100%" />
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item label="产线">
                <el-select v-model="filterForm.productionLine" placeholder="请选择产线" clearable style="width: 100%">
                  <el-option
                    v-for="line in filterOptions.productionLines"
                    :key="line"
                    :label="line"
                    :value="line"
                  />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="5">
              <el-form-item label="月份">
                <el-select v-model="filterForm.month" placeholder="请选择月份" clearable style="width: 100%">
                  <el-option
                    v-for="month in filterOptions.months"
                    :key="month"
                    :label="month"
                    :value="month"
                  />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="5">
              <el-form-item label="数据类型">
                <el-select v-model="filterForm.dataType" placeholder="请选择数据类型" clearable style="width: 100%">
                  <el-option
                    v-for="type in filterOptions.dataTypes"
                    :key="type"
                    :label="type"
                    :value="type"
                  />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="2">
              <el-form-item label=" ">
                <el-button type="primary" @click="fetchSettlementData">查询</el-button>
              </el-form-item>
            </el-col>
          </el-row>
          <el-row>
            <el-col :span="24">
              <el-form-item>
                <el-button @click="resetFilter">重置</el-button>
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>
      </div>
      
      <div class="data-table-container">
        <el-table
          v-loading="dataLoading"
          :data="settlementData"
          border
          style="width: 100%"
          height="400"
        >
          <el-table-column prop="projectId" label="项目ID" width="150" />
          <el-table-column prop="productionLine" label="产线" width="150" />
          <el-table-column prop="month" label="月份" width="120" />
          <el-table-column prop="dataType" label="数据类型" width="100">
            <template #default="scope">
              <el-tag :type="scope.row.dataType === '生产' ? 'primary' : 'success'">
                {{ scope.row.dataType }}
              </el-tag>
            </template>
          </el-table-column>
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
import { customerSettlementCycleApi } from '../utils/api'

const userStore = useUserStore()
const uploadHeaders = ref({})
const uploadRecords = ref([])

// 数据对话框相关
const dataDialogVisible = ref(false)
const dataLoading = ref(false)
const settlementData = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const totalItems = ref(0)

// 筛选表单
const filterForm = ref({
  projectId: '',
  productionLine: '',
  month: '',
  dataType: ''
})

// 可用的筛选选项
const filterOptions = ref({
  projectIds: [],
  productionLines: [],
  months: [],
  dataTypes: []
})

// 文件结构数据
const fileStructureData = [
  { column: 'A列', field: '项目ID', description: '项目唯一标识，不能为空', example: 'PROJ-001' },
  { column: 'B列', field: '产线', description: '产线名称', example: '自动驾驶产线' },
  { column: 'C列', field: '月份', description: '月份信息', example: '2023-12' }
]

// 示例数据
const exampleData = [
  {
    projectId: 'PROJ-001',
    productionLine: '自动驾驶产线',
    month: '2023-12'
  },
  {
    projectId: 'PROJ-002',
    productionLine: '智慧城市产线',
    month: '2023-12'
  },
  {
    projectId: 'PROJ-003',
    productionLine: '自动驾驶产线',
    month: '2024-01'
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
  const savedRecords = localStorage.getItem('customerSettlementCycleUploadRecords')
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
    localStorage.setItem('customerSettlementCycleUploadRecords', JSON.stringify(recordsToSave))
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
    localStorage.removeItem('customerSettlementCycleUploadRecords')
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
  fetchFilterOptions() // 先加载筛选选项
  fetchSettlementData() // 再加载数据
}

// 获取筛选选项
const fetchFilterOptions = async () => {
  try {
    const response = await customerSettlementCycleApi.getFilters()
    console.log('筛选选项API响应:', response.data) // 添加调试信息
    if (response.data) {
      filterOptions.value = {
        projectIds: response.data.projectIds || [],
        productionLines: response.data.productionLines || [],
        months: response.data.months || [],
        dataTypes: response.data.dataTypes || []
      }
      console.log('筛选选项已更新:', filterOptions.value) // 添加调试信息
    }
  } catch (error) {
    console.error('获取筛选选项失败:', error)
    ElMessage.error('获取筛选选项失败')
  }
}

// 获取结算数据
const fetchSettlementData = async () => {
  dataLoading.value = true
  try {
    const params = {
      page: currentPage.value,
      size: pageSize.value,
      project_id: filterForm.value.projectId,
      production_line: filterForm.value.productionLine,
      month: filterForm.value.month,
      data_type: filterForm.value.dataType
    }
    
    // 过滤掉空值
    Object.keys(params).forEach(key => {
      if (params[key] === '') {
        delete params[key]
      }
    })
    
    const response = await customerSettlementCycleApi.getData(params)
    console.log('结算数据API响应:', response.data) // 添加调试信息

    if (response.data && response.data.items) {
      settlementData.value = response.data.items
      totalItems.value = response.data.total || 0
      console.log('结算数据已加载:', settlementData.value.length, '条记录') // 添加调试信息
    } else {
      settlementData.value = []
      totalItems.value = 0
      console.log('没有找到结算数据') // 添加调试信息
    }
  } catch (error) {
    console.error('获取结算数据失败:', error)
    ElMessage.error('获取数据失败: ' + (error.response?.data?.detail || error.message))
    settlementData.value = []
    totalItems.value = 0
  } finally {
    dataLoading.value = false
  }
}

// 刷新数据
const refreshData = () => {
  fetchSettlementData()
}

// 重置筛选条件
const resetFilter = () => {
  filterForm.value = {
    projectId: '',
    productionLine: '',
    month: '',
    dataType: ''
  }
  currentPage.value = 1
  fetchSettlementData()
}

// 处理页码变化
const handleCurrentChange = (page) => {
  currentPage.value = page
  fetchSettlementData()
}

// 处理每页数量变化
const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
  fetchSettlementData()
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
.customer-settlement-cycle {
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
  margin-bottom: 20px;
  padding: 15px;
  background-color: #f8f9fa;
  border-radius: 6px;
  border: 1px solid #e9ecef;
}

.filter-form {
  width: 100%;
}

.filter-form .el-form-item {
  margin-bottom: 0;
}

.filter-form .el-form-item__label {
  font-weight: 500;
  color: #495057;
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