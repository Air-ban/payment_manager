<template>
  <div class="upload-container">
    <el-card>
      <template #header>
        <span>上传作业人员数据</span>
      </template>
      
      <el-upload
        class="upload-area"
        drag
        :action="uploadAction"
        :headers="uploadHeaders"
        :before-upload="beforeUpload"
        :on-success="handleSuccess"
        :on-error="handleError"
        accept=".xlsx,.xls"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          拖拽文件到此处或 <em>点击上传</em>
        </div>
        <template #tip>
          <div class="el-upload__tip">
            只能上传 Excel 文件 (.xlsx, .xls)，文件大小不超过 10MB
          </div>
        </template>
      </el-upload>
      
      <el-divider />
      
      <div class="upload-instructions">
        <h3>上传说明</h3>
        <el-alert
          title="请确保Excel文件包含以下列："
          type="info"
          :closable="false"
          style="margin-bottom: 15px;"
        >
          <ul>
            <li><strong>A列：</strong>任务编码</li>
            <li><strong>B列：</strong>项目ID</li>
            <li><strong>D列：</strong>产线名称</li>
            <li><strong>J列：</strong>框数量</li>
            <li><strong>AB列：</strong>质检轮次</li>
          </ul>
        </el-alert>
        
        <el-alert
          title="数据处理规则："
          type="warning"
          :closable="false"
          style="margin-bottom: 15px;"
        >
          <p>当遇到同一个任务编码多次出现时，系统将自动筛选质检轮次(AB列)次数最多的那一条记录，并保留其框数量(J列)数据。</p>
        </el-alert>
        
        <el-collapse>
          <el-collapse-item title="Excel文件结构示例" name="1">
            <el-table :data="fileStructure" size="small">
              <el-table-column prop="column" label="列" width="80" />
              <el-table-column prop="field" label="字段" />
              <el-table-column prop="description" label="说明" />
              <el-table-column prop="example" label="示例" />
            </el-table>
          </el-collapse-item>
          
          <el-collapse-item title="数据处理示例" name="2">
            <div class="example-container">
              <p>假设有以下数据：</p>
              <el-table :data="exampleData" size="small">
                <el-table-column prop="taskCode" label="任务编码(A列)" />
                <el-table-column prop="projectId" label="项目ID(B列)" />
                <el-table-column prop="productionLine" label="产线名称(D列)" />
                <el-table-column prop="boxCount" label="框数量(J列)" />
                <el-table-column prop="qcRound" label="质检轮次(AB列)" />
              </el-table>
              
              <p style="margin-top: 15px;">处理结果：</p>
              <el-table :data="processedData" size="small">
                <el-table-column prop="taskCode" label="任务编码" />
                <el-table-column prop="projectId" label="项目ID" />
                <el-table-column prop="productionLine" label="产线名称" />
                <el-table-column prop="boxCount" label="框数量" />
                <el-table-column prop="qcRound" label="质检轮次" />
                <el-table-column prop="note" label="说明" />
              </el-table>
            </div>
          </el-collapse-item>
        </el-collapse>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'

const userStore = useUserStore()

const uploadAction = computed(() => '/api/upload-worker-data')
const uploadHeaders = computed(() => ({
  Authorization: `Bearer ${userStore.token}`
}))

const fileStructure = [
    { column: '任务编码', field: '任务编码', description: '任务的唯一标识', example: 'TASK001' },
    { column: '项目ID', field: '项目ID', description: '所属项目的ID', example: 'PROJ123' },
    { column: '产线名称', field: '产线名称', description: '生产线的名称', example: '产线A' },
    { column: '3D框要数数', field: '3D框要数数', description: '3D框要素的数量', example: '150' },
    { column: '质检轮次', field: '质检轮次', description: '质检的轮次数', example: '3' }
  ]

const exampleData = [
  { taskCode: 'TASK001', projectId: 'PROJ123', productionLine: '产线A', boxCount: 100, qcRound: 1 },
  { taskCode: 'TASK001', projectId: 'PROJ123', productionLine: '产线A', boxCount: 120, qcRound: 2 },
  { taskCode: 'TASK001', projectId: 'PROJ123', productionLine: '产线A', boxCount: 150, qcRound: 3 },
  { taskCode: 'TASK002', projectId: 'PROJ456', productionLine: '产线B', boxCount: 200, qcRound: 1 },
  { taskCode: 'TASK002', projectId: 'PROJ456', productionLine: '产线B', boxCount: 180, qcRound: 2 }
]

const processedData = [
  { taskCode: 'TASK001', projectId: 'PROJ123', productionLine: '产线A', boxCount: 150, qcRound: 3, note: '保留质检轮次最多的记录' },
  { taskCode: 'TASK002', projectId: 'PROJ456', productionLine: '产线B', boxCount: 180, qcRound: 2, note: '保留质检轮次最多的记录' }
]

const beforeUpload = (file) => {
  const isExcel = file.type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' ||
                  file.type === 'application/vnd.ms-excel'
  const isLt10M = file.size / 1024 / 1024 < 10

  if (!isExcel) {
    ElMessage.error('只能上传 Excel 文件!')
    return false
  }
  if (!isLt10M) {
    ElMessage.error('文件大小不能超过 10MB!')
    return false
  }
  return true
}

const handleSuccess = (response) => {
  let message = `作业人员数据上传成功，共处理 ${response.records_count} 条记录`
  
  if (response.deduplicated_records > 0) {
    message += `，去重了 ${response.deduplicated_records} 条重复记录`
  }
  
  ElMessage.success(message)
}

const handleError = (error) => {
  let errorMessage = '数据上传失败'
  
  if (error.response && error.response.data && error.response.data.detail) {
    errorMessage = error.response.data.detail
  }
  
  ElMessage.error(errorMessage)
  console.error('上传错误:', error)
}
</script>

<style scoped>
.upload-container {
  padding: 20px;
}

.upload-area {
  width: 100%;
}

.upload-instructions {
  margin-top: 20px;
}

.upload-instructions h3 {
  margin-bottom: 15px;
  color: #333;
}

.el-upload__tip {
  color: #666;
  font-size: 12px;
  margin-top: 10px;
}

.example-container {
  padding: 10px;
  background-color: #f9f9f9;
  border-radius: 4px;
}

.example-container p {
  margin-bottom: 10px;
  font-weight: 500;
}
</style>