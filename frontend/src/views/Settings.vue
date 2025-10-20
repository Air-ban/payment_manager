<template>
  <div class="settings">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>系统设置</span>
        </div>
      </template>
      
      <el-form :model="settingsForm" :rules="rules" ref="settingsFormRef" label-width="150px">
        <el-form-item label="培训单价（元）" prop="training_price">
          <el-input-number 
            v-model="settingsForm.training_price" 
            :min="0" 
            :step="10" 
            :precision="2"
            style="width: 200px;"
          />
          <span style="margin-left: 10px; color: #909399;">元/积分</span>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" :loading="submitLoading" @click="handleSubmit">保存设置</el-button>
          <el-button @click="loadSettings">重置</el-button>
        </el-form-item>
      </el-form>
      
      <el-divider />
      
      <div class="settings-info">
        <h4>设置说明</h4>
        <ul>
          <li>培训单价用于计算员工的培训结算金额</li>
          <li>培训结算 = 培训积分 × 培训单价</li>
          <li>修改后会影响后续薪资计算，请谨慎操作</li>
        </ul>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../utils/api'

const submitLoading = ref(false)
const settingsFormRef = ref()

const settingsForm = reactive({
  training_price: 100.00
})

const rules = {
  training_price: [
    { required: true, message: '请输入培训单价', trigger: 'blur' },
    { type: 'number', min: 0, message: '培训单价不能小于0', trigger: 'blur' }
  ]
}

const loadSettings = async () => {
  try {
    const response = await api.get('/settings/training-price')
    settingsForm.training_price = response.data.training_unit_price
  } catch (error) {
    console.error('加载设置失败:', error)
    ElMessage.error('加载设置失败')
  }
}

const handleSubmit = async () => {
  if (!settingsFormRef.value) return
  
  await settingsFormRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        await api.put('/settings/training-price', {
          training_unit_price: settingsForm.training_price
        })
        ElMessage.success('设置保存成功')
      } catch (error) {
        ElMessage.error('设置保存失败')
      } finally {
        submitLoading.value = false
      }
    }
  })
}

onMounted(() => {
  loadSettings()
})
</script>

<style scoped>
.settings {
  max-width: 800px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.settings-info {
  margin-top: 20px;
}

.settings-info h4 {
  margin-bottom: 10px;
  color: #303133;
}

.settings-info ul {
  margin: 0;
  padding-left: 20px;
}

.settings-info li {
  margin-bottom: 8px;
  color: #606266;
}
</style>