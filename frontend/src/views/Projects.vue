<template>
  <div class="projects">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>项目管理</span>
          <div class="header-actions">
            <el-button
              type="danger"
              :disabled="selectedProjects.length === 0"
              @click="handleBatchDelete"
            >
              批量删除 ({{ selectedProjects.length }})
            </el-button>
            <el-button type="primary" @click="showAddDialog">添加项目</el-button>
            <el-button type="success" @click="showImportDialog">导入项目</el-button>
          </div>
        </div>
      </template>
      
      <el-table :data="projects" style="width: 100%" v-loading="loading" @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="55" />
        <el-table-column prop="period" label="结算周期" width="120" />
        <el-table-column prop="first_level_project" label="一级项目" />
        <el-table-column prop="work_item_name" label="作业项名称" />
        <el-table-column prop="work_item_level" label="作业项等级" width="120" />
        <el-table-column prop="efficiency_standard" label="标效" width="100">
          <template #default="{ row }">
            {{ row.efficiency_standard }}
          </template>
        </el-table-column>
        <el-table-column prop="client" label="甲方" width="120" />
        <el-table-column prop="role" label="角色" width="80" />
        <el-table-column prop="settlement_type" label="结算类型" width="80" />
        <el-table-column prop="unit_price" label="积分" width="100">
          <template #default="{ row }">
            {{ row.unit_price }}
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="text" @click="handleEdit(row)">编辑</el-button>
            <el-button type="text" style="color: #f56c6c;" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
    
    <!-- 添加/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="600px"
    >
      <el-form :model="projectForm" :rules="rules" ref="projectFormRef" label-width="100px">
        <el-form-item label="结算周期" prop="period">
          <el-input v-model="projectForm.period" placeholder="如：2024年1月" />
        </el-form-item>
        
        <el-form-item label="一级项目" prop="first_level_project">
          <el-input v-model="projectForm.first_level_project" />
        </el-form-item>
        
        <el-form-item label="作业项名称" prop="work_item_name">
          <el-input v-model="projectForm.work_item_name" />
        </el-form-item>
        
        <el-form-item label="作业项等级" prop="work_item_level">
          <el-input v-model="projectForm.work_item_level" placeholder="请输入作业项等级（可选）" />
        </el-form-item>
        
        <el-form-item label="标效" prop="efficiency_standard">
          <el-input 
            v-model="projectForm.efficiency_standard" 
            placeholder="请输入单人单日产出量要求"
          />
        </el-form-item>
        
        <el-form-item label="甲方" prop="client">
          <el-input v-model="projectForm.client" />
        </el-form-item>
        
        <el-form-item label="角色" prop="role">
          <el-select v-model="projectForm.role" style="width: 100%;">
            <el-option label="质检" value="质检" />
            <el-option label="制作" value="制作" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="结算类型" prop="settlement_type">
          <el-select v-model="projectForm.settlement_type" placeholder="请选择结算类型">
            <el-option label="点" value="点"></el-option>
            <el-option label="线" value="线"></el-option>
            <el-option label="框" value="框"></el-option>
            <el-option label="帧" value="帧"></el-option>
            <el-option label="3D框" value="3D框"></el-option>
            <el-option label="2D框" value="2D框"></el-option>
          </el-select>
        </el-form-item>
        
        <el-form-item label="积分" prop="unit_price">
          <el-input 
            v-model="projectForm.unit_price" 
            placeholder="请输入积分"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 导入项目对话框 -->
    <el-dialog title="导入项目" v-model="importDialogVisible" width="500px">
      <el-upload
        class="upload-demo"
        drag
        :action="importUrl"
        :headers="uploadHeaders"
        :on-success="handleImportSuccess"
        :on-error="handleImportError"
        :before-upload="beforeImportUpload"
        accept=".xlsx,.xls"
        name="file"
        :with-credentials="true"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          拖拽Excel文件到此处或 <em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            只能上传Excel文件，文件格式：A列周期、B列一级项目、C列作业项名称、D列甲方、E列类型、F列结算类型、G列作业项等级（可选）、H列标效、J列积分
          </div>
        </template>
      </el-upload>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import api from '../utils/api'

const loading = ref(false)
const submitLoading = ref(false)
const dialogVisible = ref(false)
const importDialogVisible = ref(false)
const dialogTitle = ref('')
const projects = ref([])
const projectFormRef = ref()
const selectedProjects = ref([])

const projectForm = reactive({
  id: null,
  period: '',
  first_level_project: '',
  work_item_name: '',
  work_item_level: '',
  efficiency_standard: 0,
  client: '',
  role: '',
  settlement_type: '',
  unit_price: 0
})

const rules = {
  period: [{ required: true, message: '请输入结算周期', trigger: 'blur' }],
  first_level_project: [{ required: true, message: '请输入一级项目', trigger: 'blur' }],
  work_item_name: [{ required: true, message: '请输入作业项名称', trigger: 'blur' }],
  efficiency_standard: [
    { required: true, message: '请输入标效', trigger: 'blur' },
    { pattern: /^\d+(\.\d+)?$/, message: '标效必须是数字', trigger: 'blur' }
  ],
  client: [{ required: true, message: '请输入甲方', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
  settlement_type: [{ required: true, message: '请选择结算类型', trigger: 'change' }],
  unit_price: [
    { required: true, message: '请输入积分', trigger: 'blur' },
    { pattern: /^\d+(\.\d+)?$/, message: '积分必须是数字', trigger: 'blur' }
  ]
}

// 导入相关
const importUrl = ref('/api/projects/import')
const uploadHeaders = ref({})

const loadProjects = async () => {
  loading.value = true
  try {
    const response = await api.get('/projects')
    projects.value = response.data
  } catch (error) {
    console.error('加载项目失败:', error)
    ElMessage.error('加载项目失败')
  } finally {
    loading.value = false
  }
}

const showAddDialog = () => {
  dialogTitle.value = '添加项目'
  resetForm()
  dialogVisible.value = true
}

const showImportDialog = () => {
  importDialogVisible.value = true
}

const handleEdit = (row) => {
  dialogTitle.value = '编辑项目'
  Object.assign(projectForm, row)
  dialogVisible.value = true
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除这个项目吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await api.delete(`/projects/${row.id}`)
    ElMessage.success('删除成功')
    loadProjects()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 批量选择处理
const handleSelectionChange = (selection) => {
  selectedProjects.value = selection
}

// 批量删除处理
const handleBatchDelete = async () => {
  if (selectedProjects.value.length === 0) {
    ElMessage.warning('请先选择要删除的项目')
    return
  }

  try {
    // 获取选中项目的名称用于确认对话框
    const projectNames = selectedProjects.value.map(p =>
      `${p.first_level_project}-${p.work_item_name}`
    ).join('、')

    await ElMessageBox.confirm(
      `确定要删除以下 ${selectedProjects.value.length} 个项目吗？\n\n${projectNames}`,
      '批量删除确认',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        dangerouslyUseHTMLString: true
      }
    )

    const projectIds = selectedProjects.value.map(p => p.id)
    const response = await api.delete('/projects/batch', { data: projectIds })

    ElMessage.success(response.data.message)
    selectedProjects.value = [] // 清空选择
    loadProjects() // 重新加载数据
  } catch (error) {
    if (error !== 'cancel') {
      console.error('批量删除失败:', error)
      ElMessage.error(error.response?.data?.detail || '批量删除失败')
    }
  }
}

const handleSubmit = async () => {
  if (!projectFormRef.value) return
  
  await projectFormRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        // 转换数据类型
        const submitData = {
          ...projectForm,
          efficiency_standard: parseFloat(projectForm.efficiency_standard),
          unit_price: parseFloat(projectForm.unit_price)
        }
        
        if (projectForm.id) {
          await api.put(`/projects/${projectForm.id}`, submitData)
        } else {
          await api.post('/projects', submitData)
        }
        ElMessage.success('保存成功')
        dialogVisible.value = false
        loadProjects()
      } catch (error) {
        ElMessage.error('保存失败')
      } finally {
        submitLoading.value = false
      }
    }
  })
}

const resetForm = () => {
  projectForm.id = null
  projectForm.period = ''
  projectForm.first_level_project = ''
  projectForm.work_item_name = ''
  projectForm.work_item_level = ''
  projectForm.efficiency_standard = 0
  projectForm.client = ''
  projectForm.role = ''
  projectForm.settlement_type = ''
  projectForm.unit_price = 0
}

const formatDate = (dateString) => {
  return new Date(dateString).toLocaleString('zh-CN')
}

const handleImportSuccess = (response) => {
  console.log('项目导入成功:', response)
  ElMessage.success(response.message)
  importDialogVisible.value = false
  loadProjects()
}

const handleImportError = (error) => {
  console.error('项目导入错误:', error)
  console.error('错误详情:', error.response)
  
  let message = '导入失败'
  if (error.response?.data?.detail) {
    message = error.response.data.detail
  } else if (error.response?.data?.message) {
    message = error.response.data.message
  } else if (error.message) {
    message = error.message
  }
  
  // 如果是422错误，显示详细信息
  if (error.response?.status === 422 && error.response?.data?.detail) {
    const details = error.response.data.detail
    if (Array.isArray(details)) {
      message = details.map(d => d.msg || d.message).join(', ')
    }
  }
  
  ElMessage.error(message)
}

const beforeImportUpload = (file) => {
  const isExcel = file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' ||
                 file.type === 'application/vnd.ms-excel'
  if (!isExcel) {
    ElMessage.error('只能上传Excel文件!')
    return false
  }
  
  // 检查token是否存在
  const token = localStorage.getItem('token')
  if (!token) {
    ElMessage.error('请先登录!')
    return false
  }
  
  // 确保请求头已设置
  uploadHeaders.value = {
    Authorization: `Bearer ${token}`
  }
  
  console.log('准备上传文件:', file.name)
  console.log('请求头:', uploadHeaders.value)
  return true
}

onMounted(() => {
  loadProjects()
  // 设置上传请求头
  const token = localStorage.getItem('token')
  if (token) {
    uploadHeaders.value = {
      Authorization: `Bearer ${token}`
    }
  }
})
</script>

<style scoped>
.projects {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 10px;
}

/* 批量选择样式优化 */
:deep(.el-table .el-table__header-wrapper .el-table__header .el-table-column--selection .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
}

:deep(.el-table .el-table__body-wrapper .el-table__body .el-table-column--selection .cell) {
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>