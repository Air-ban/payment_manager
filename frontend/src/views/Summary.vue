<template>
  <div class="summary">
    <el-card>
      <template #header>
        <el-tabs v-model="activeTab" @tab-change="handleTabChange">
          <el-tab-pane label="薪资汇总" name="salary" />
          <el-tab-pane label="最终汇总" name="final" />
        </el-tabs>
      </template>
      
      <el-form :model="form" label-width="120px">
        <el-form-item label="结算周期">
          <el-select v-model="form.period" placeholder="请选择结算周期" style="width: 200px;">
            <el-option v-for="period in periods" :key="period" :label="period" :value="period" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="部门筛选">
          <el-select v-model="form.departments" multiple placeholder="请选择部门" style="width: 300px;">
            <el-option v-for="dept in departments" :key="dept.name" :label="dept.name" :value="dept.name" />
          </el-select>
          <el-button type="text" @click="form.departments = []" style="margin-left: 10px;">清空</el-button>
        </el-form-item>
        
        <el-form-item label="导出格式">
          <el-radio-group v-model="form.format">
            <el-radio label="excel">Excel</el-radio>
            <el-radio label="csv">CSV</el-radio>
          </el-radio-group>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="handleDownload">
            <el-icon><Download /></el-icon>
            {{ activeTab === 'salary' ? '下载薪资汇总表' : '下载最终汇总表' }}
          </el-button>
          <el-button @click="handlePreview">预览数据</el-button>
        </el-form-item>
      </el-form>
      
      <el-divider />
      
      <div class="preview-section" v-if="showPreview">
        <h3>数据预览</h3>
        <el-alert
          v-if="previewData.length === 0"
          title="暂无数据"
          type="info"
          :closable="false"
        />
        <el-table v-else :data="previewData" style="width: 100%" max-height="400">
          <el-table-column v-if="activeTab === 'salary'" prop="department" label="部门" width="120" />
          <el-table-column v-if="activeTab === 'salary'" prop="project" label="项目" width="150" />
          <el-table-column prop="employee_name" label="员工姓名" width="100" />
          <el-table-column v-if="activeTab === 'salary'" prop="task_id" label="任务ID" width="120" />
          <el-table-column v-if="activeTab === 'salary'" prop="role" label="角色" width="80" />
          <el-table-column v-if="activeTab === 'salary'" prop="settlement_quantity" label="结算量" width="100" />
          <el-table-column v-if="activeTab === 'salary'" prop="final_points" label="最终积分" width="100" />
          <el-table-column v-if="activeTab === 'final'" prop="period" label="结算周期" width="120" />
          <el-table-column v-if="activeTab === 'final'" prop="department" label="部门" width="120" />
          <el-table-column v-if="activeTab === 'final'" prop="total_points" label="总积分" width="100" />
          <el-table-column v-if="activeTab === 'final'" prop="employee_level" label="人员等级" width="100" />
          <el-table-column v-if="activeTab === 'final'" prop="final_price" label="最终价格" width="120">
            <template #default="{ row }">
              <span style="color: #f56c6c; font-weight: bold;">¥{{ row.final_price }}</span>
            </template>
          </el-table-column>
          <el-table-column v-if="activeTab === 'salary'" prop="training_settlement" label="培训结算" width="100">
            <template #default="{ row }">
              ¥{{ row.training_settlement }}
            </template>
          </el-table-column>
          <el-table-column v-if="activeTab === 'salary'" prop="additional_amount" label="附加金额" width="100">
            <template #default="{ row }">
              ¥{{ row.additional_amount }}
            </template>
          </el-table-column>
          <el-table-column v-if="activeTab === 'salary'" prop="final_salary" label="最终薪资" width="120">
            <template #default="{ row }">
              <span style="color: #f56c6c; font-weight: bold;">¥{{ row.final_salary }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>
    
    <el-card style="margin-top: 20px;">
      <template #header>
        <span>导出历史</span>
      </template>
      
      <el-table :data="exportHistory" style="width: 100%">
        <el-table-column prop="period" label="结算周期" width="120" />
        <el-table-column prop="export_time" label="导出时间" width="180" />
        <el-table-column prop="file_size" label="文件大小" width="100" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === '成功' ? 'success' : 'danger'">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button type="text" @click="downloadFile(row.file_path)">重新下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../utils/api'

const loading = ref(false)
const showPreview = ref(false)
const periods = ref([])
const departments = ref([])
const previewData = ref([])
const exportHistory = ref([])
const activeTab = ref('salary')

const form = reactive({
  period: '',
  departments: [],
  format: 'excel'
})

const loadPeriods = async () => {
  try {
    const response = await api.get('/salary-records/periods')
    periods.value = response.data
  } catch (error) {
    console.error('加载结算周期失败:', error)
  }
}

const loadDepartments = async () => {
  try {
    const response = await api.get('/departments')
    departments.value = response.data
  } catch (error) {
    console.error('加载部门失败:', error)
  }
}

const loadExportHistory = async () => {
  try {
    const response = await api.get('/export-history')
    exportHistory.value = response.data
  } catch (error) {
    console.error('加载导出历史失败:', error)
  }
}

const handlePreview = async () => {
  if (!form.period) {
    ElMessage.warning('请选择结算周期')
    return
  }
  
  loading.value = true
  try {
    const endpoint = activeTab.value === 'salary' ? '/salary-records/preview' : '/final-summary/preview'
    const response = await api.get(endpoint, {
      params: {
        period: form.period,
        departments: form.departments.join(',')
      }
    })
    previewData.value = response.data
    showPreview.value = true
  } catch (error) {
    ElMessage.error('预览数据加载失败')
  } finally {
    loading.value = false
  }
}

const handleDownload = async () => {
  if (!form.period) {
    ElMessage.warning('请选择结算周期')
    return
  }
  
  loading.value = true
  try {
    const endpoint = activeTab.value === 'salary' ? '/download-summary' : '/final-summary'
    const filePrefix = activeTab.value === 'salary' ? '薪资汇总' : '最终汇总'
    
    const response = await api.get(endpoint, {
      params: {
        period: form.period,
        departments: form.departments.join(','),
        format: form.format
      },
      responseType: 'blob'
    })
    
    // 创建下载链接
    const blob = new Blob([response.data])
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${filePrefix}_${form.period}.${form.format === 'excel' ? 'xlsx' : 'csv'}`
    link.click()
    
    window.URL.revokeObjectURL(url)
    ElMessage.success('下载成功')
    
    // 重新加载导出历史
    loadExportHistory()
  } catch (error) {
    ElMessage.error('下载失败')
  } finally {
    loading.value = false
  }
}

const downloadFile = (filePath) => {
  // 实现文件重新下载逻辑
  window.open(`/api/download/${filePath}`, '_blank')
}

const handleTabChange = () => {
  // 切换选项卡时重置预览数据
  showPreview.value = false
  previewData.value = []
}

onMounted(() => {
  loadPeriods()
  loadDepartments()
  loadExportHistory()
})
</script>

<style scoped>
.summary {
  padding: 20px;
}

.preview-section {
  margin-top: 20px;
}

.preview-section h3 {
  margin-bottom: 15px;
  color: #333;
}
</style>