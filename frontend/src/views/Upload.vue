<template>
  <div class="upload-container">
    <el-card>
      <template #header>
        <span>上传薪资数据</span>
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
          title="请确保Excel文件包含以下工作表："
          type="info"
          :closable="false"
          style="margin-bottom: 15px;"
        >
          <ul>
            <li><strong>作业数据汇总：</strong>包含员工的基本工作数据和积分信息</li>
            <li><strong>培训：</strong>包含员工的培训记录和培训结算</li>
            <li><strong>运营&扣款：</strong>包含运营奖励和扣款信息</li>
          </ul>
        </el-alert>
        
        <el-collapse>
          <el-collapse-item title="作业数据汇总表结构" name="1">
            <el-table :data="workDataStructure" size="small">
              <el-table-column prop="column" label="列" width="80" />
              <el-table-column prop="field" label="字段" />
              <el-table-column prop="description" label="说明" />
            </el-table>
          </el-collapse-item>
          
          <el-collapse-item title="培训表结构" name="2">
            <el-table :data="trainingDataStructure" size="small">
              <el-table-column prop="column" label="列" width="80" />
              <el-table-column prop="field" label="字段" />
              <el-table-column prop="description" label="说明" />
            </el-table>
          </el-collapse-item>
          
          <el-collapse-item title="运营&扣款表结构" name="3">
            <el-table :data="operationDataStructure" size="small">
              <el-table-column prop="column" label="列" width="80" />
              <el-table-column prop="field" label="字段" />
              <el-table-column prop="description" label="说明" />
            </el-table>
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

const uploadAction = computed(() => '/api/upload-salary-data')
const uploadHeaders = computed(() => ({
  Authorization: `Bearer ${userStore.token}`
}))

const workDataStructure = [
  { column: 'A', field: '结算周期', description: '结算月份' },
  { column: 'B', field: '部门', description: '员工所属部门' },
  { column: 'C', field: '具体项目', description: '项目名称' },
  { column: 'D', field: '任务ID', description: '任务标识' },
  { column: 'E', field: '角色', description: '质检/制作' },
  { column: 'F', field: '实际人员姓名', description: '员工姓名' },
  { column: 'G', field: '结算量', description: '工作量' },
  { column: 'H', field: '积分', description: '项目积分（可为空）' },
  { column: 'I', field: '积分结算比例', description: '积分比例' },
  { column: 'J', field: '最终结算积分', description: '积分数量（可为空，系统会自动计算）' },
  { column: 'K', field: '质量扣分', description: '质量扣分' }
]

const trainingDataStructure = [
  { column: 'A', field: '结算周期', description: '结算月份' },
  { column: 'B', field: '部门', description: '员工所属部门' },
  { column: 'C', field: '项目', description: '项目名称' },
  { column: 'D', field: '实际人员姓名', description: '员工姓名' },
  { column: 'E', field: '培训类型', description: '培训类型' },
  { column: 'F', field: '培训天数', description: '培训天数' },
  { column: 'G', field: '培训单价', description: '每天培训费用' },
  { column: 'H', field: '培训评分', description: '培训评分' },
  { column: 'I', field: '培训结算', description: '培训费用' }
]

const operationDataStructure = [
  { column: 'A', field: '结算周期', description: '结算月份' },
  { column: 'B', field: '部门', description: '员工所属部门' },
  { column: 'C', field: '产线', description: '产线名称' },
  { column: 'D', field: '具体人员姓名', description: '员工姓名' },
  { column: 'G', field: '附加结算金额', description: '奖励或扣款金额' }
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
  let message = `数据上传成功，共处理 ${response.records_count} 条记录`
  
  if (response.warnings && response.warnings.length > 0) {
    message += `，有 ${response.warnings.length} 个警告`
    // 显示详细的警告信息
    response.warnings.forEach(warning => {
      ElMessage.warning(warning)
    })
  }
  
  if (response.pending_records && response.pending_records > 0) {
    message += `，${response.pending_records} 条记录待管理员补充数据后自动计算`
  }
  
  ElMessage.success(message)
}

const handleError = (error) => {
  ElMessage.error('数据上传失败，请检查文件格式')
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
</style>