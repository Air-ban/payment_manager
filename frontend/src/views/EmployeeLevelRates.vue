<template>
  <div class="employee-level-rates">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>等级单价</span>
          <el-button type="primary" @click="handleInit" :loading="initLoading" size="small">
            重置默认
          </el-button>
        </div>
      </template>
      
      <el-table :data="rates" style="width: 100%" v-loading="loading" size="small">
        <el-table-column prop="level" label="等级" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="getLevelColor(row.level)">
              {{ row.level }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="rate" label="积分（元）">
          <template #default="{ row }">
            <span style="color: #f56c6c; font-weight: bold;">{{ row.rate }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80">
          <template #default="{ row }">
            <el-button type="text" size="small" @click="handleEdit(row)">
              修改
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 编辑对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      :title="`修改${editForm.level}单价`"
      width="300px"
    >
      <div style="text-align: center; padding: 20px 0;">
        <el-tag :type="getLevelColor(editForm.level)" size="large">{{ editForm.level }}</el-tag>
        <div style="margin-top: 20px;">
          <span style="font-size: 24px; color: #f56c6c; font-weight: bold;">¥</span>
          <el-input-number
            v-model="editForm.rate"
            :min="0"
            :step="0.1"
            :precision="2"
            controls-position="right"
            size="large"
            style="width: 120px; margin-left: 10px;"
          />
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="editDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSave" :loading="saveLoading">
            确定
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../utils/api'

const loading = ref(false)
const initLoading = ref(false)
const saveLoading = ref(false)
const rates = ref([])
const editDialogVisible = ref(false)

const editForm = reactive({
  id: null,
  level: '',
  rate: 0
})

const loadRates = async () => {
  loading.value = true
  try {
    const response = await api.get('/employee-level-rates')
    rates.value = response.data
  } catch (error) {
    console.error('加载人员等级单价失败:', error)
    ElMessage.error('加载人员等级单价失败: ' + (error.response?.data?.detail || '请稍后重试'))
  } finally {
    loading.value = false
  }
}

const handleInit = async () => {
  try {
    await ElMessageBox.confirm(
      '此操作将初始化所有人员等级的默认积分，是否继续？',
      '确认初始化',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    initLoading.value = true
    const response = await api.post('/employee-level-rates/init')
    ElMessage.success(response.data.message)
    await loadRates()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('初始化失败:', error)
      ElMessage.error('初始化失败: ' + (error.response?.data?.detail || '请稍后重试'))
    }
  } finally {
    initLoading.value = false
  }
}

const handleEdit = (row) => {
  editForm.id = row.id
  editForm.level = row.level
  editForm.rate = row.rate
  editDialogVisible.value = true
}

const handleSave = async () => {
  saveLoading.value = true
  try {
    const response = await api.put(`/employee-level-rates/${editForm.level}`, {
      rate: editForm.rate
    })
    ElMessage.success('积分更新成功')
    editDialogVisible.value = false
    await loadRates()
  } catch (error) {
    console.error('更新失败:', error)
    ElMessage.error('更新失败: ' + (error.response?.data?.detail || '请稍后重试'))
  } finally {
    saveLoading.value = false
  }
}

const getLevelColor = (level) => {
  const colors = {
    'P1': 'info',
    'P2': 'success',
    'P3': 'warning',
    'P4': 'danger',
    'P5': '',
    'P6': 'primary'
  }
  return colors[level] || 'info'
}



onMounted(() => {
  loadRates()
})
</script>

<style scoped>
.employee-level-rates {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>

ElMessageBox.confirm(`确定要初始化 ${this.selectedLevel} 等级的积分吗？`, '确认', {