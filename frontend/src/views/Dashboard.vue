<template>
  <div class="dashboard-container">
    <div class="dashboard-header">
      <h1 class="dashboard-title">仪表盘</h1>
      <p class="dashboard-subtitle">欢迎使用薪资管理系统</p>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-container">
      <div class="loading-spinner"></div>
      <p>正在加载数据...</p>
    </div>

    <!-- 错误提示 -->
    <div v-if="error" class="error-message">
      <i class="fas fa-exclamation-triangle"></i>
      <span>{{ error }}</span>
      <button @click="loadDashboardData" class="retry-btn">重试</button>
    </div>

    <!-- 统计卡片 -->
    <div v-if="!loading && !error" class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon">
          <i class="fas fa-users"></i>
        </div>
        <div class="stat-content">
          <div class="stat-number">{{ stats.totalEmployees }}</div>
          <div class="stat-label">总员工数</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon">
          <i class="fas fa-file-invoice"></i>
        </div>
        <div class="stat-content">
          <div class="stat-number">{{ stats.monthlyRecords }}</div>
          <div class="stat-label">本月记录</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon">
          <i class="fas fa-yen-sign"></i>
        </div>
        <div class="stat-content">
          <div class="stat-number">¥{{ stats.monthlySalary }}</div>
          <div class="stat-label">本月薪资</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon">
          <i class="fas fa-star"></i>
        </div>
        <div class="stat-content">
          <div class="stat-number">{{ stats.avgPoints }}</div>
          <div class="stat-label">平均积分</div>
        </div>
      </div>
    </div>
    
    <!-- 最近记录 -->
    <div v-if="!loading && !error" class="recent-records-section">
      <h3 class="section-title">最近薪资记录</h3>
      <div class="records-table">
        <div class="table-header">
          <div class="header-cell">员工姓名</div>
          <div class="header-cell">项目</div>
          <div class="header-cell">积分</div>
          <div class="header-cell">薪资</div>
        </div>
        <div class="table-body">
          <div v-for="record in recentRecords" :key="record.id" class="table-row">
            <div class="cell">{{ record.employee_name }}</div>
            <div class="cell">{{ record.project }}</div>
            <div class="cell">{{ record.final_points }}</div>
            <div class="cell">¥{{ record.final_salary }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 部门统计 -->
    <div v-if="!loading && !error" class="department-stats-section">
      <h3 class="section-title">部门统计</h3>
      <div class="department-list">
        <div v-for="dept in departmentStats" :key="dept.name" class="dept-item">
          <div class="dept-info">
            <span class="dept-name">{{ dept.name }}</span>
            <span class="dept-count">{{ dept.count }}人</span>
          </div>
          <div class="progress-bar">
            <div 
              class="progress-fill" 
              :style="{ width: dept.percentage + '%' }"
              :class="'progress-' + dept.status"
            ></div>
          </div>
          <div class="dept-percentage">{{ dept.percentage }}%</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../utils/api'

const loading = ref(false)
const error = ref('')

const stats = ref({
  totalEmployees: 0,
  monthlyRecords: 0,
  monthlySalary: '0',
  avgPoints: 0
})

const recentRecords = ref([])

const departmentStats = ref([])

const loadDashboardData = async () => {
  loading.value = true
  error.value = ''
  try {
    const response = await api.get('/dashboard/stats')
    const data = response.data
    
    // 更新统计数据
    stats.value = {
      totalEmployees: data.totalEmployees,
      monthlyRecords: data.monthlyRecords,
      monthlySalary: data.monthlySalary,
      avgPoints: data.avgPoints
    }
    
    // 更新最近记录
    recentRecords.value = data.recentRecords
    
    // 更新部门统计
    departmentStats.value = data.departmentStats
    
  } catch (err) {
    console.error('加载仪表盘数据失败:', err)
    error.value = err.response?.data?.detail || '加载仪表盘数据失败'
  } finally {
    loading.value = false
  }
}

const clearError = () => {
  error.value = ''
}

onMounted(loadDashboardData)
</script>

<style scoped>
.dashboard-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.dashboard-header {
  margin-bottom: 30px;
}

.dashboard-title {
  font-size: 28px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 8px;
}

.dashboard-subtitle {
  font-size: 16px;
  color: #7f8c8d;
  margin: 0;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 200px;
  color: #909399;
}

.loading-spinner {
  width: 48px;
  height: 48px;
  border: 4px solid #f3f3f3;
  border-top: 4px solid #3498db;
  border-radius: 50%;
  animation: rotate 1s linear infinite;
  margin-bottom: 16px;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.error-message {
  background: #fff5f5;
  border: 1px solid #feb2b2;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  color: #c53030;
}

.error-message i {
  font-size: 20px;
}

.retry-btn {
  background: #3498db;
  color: white;
  border: none;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  margin-left: auto;
}

.retry-btn:hover {
  background: #2980b9;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  gap: 20px;
  transition: transform 0.2s ease;
}

.stat-card:hover {
  transform: translateY(-2px);
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: white;
}

.stat-card:nth-child(1) .stat-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-card:nth-child(2) .stat-icon {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-card:nth-child(3) .stat-icon {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.stat-card:nth-child(4) .stat-icon {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.stat-content {
  flex: 1;
}

.stat-number {
  font-size: 32px;
  font-weight: 700;
  color: #2c3e50;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: #7f8c8d;
  font-weight: 500;
}

.recent-records-section,
.department-stats-section {
  background: white;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.section-title {
  font-size: 20px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 20px;
}

.records-table {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
}

.table-header {
  background: #f7fafc;
  display: grid;
  grid-template-columns: 1fr 1fr 1fr 1fr;
  border-bottom: 1px solid #e2e8f0;
}

.header-cell {
  padding: 12px 16px;
  font-weight: 600;
  color: #4a5568;
  font-size: 14px;
}

.table-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr 1fr;
  border-bottom: 1px solid #e2e8f0;
}

.table-row:last-child {
  border-bottom: none;
}

.cell {
  padding: 12px 16px;
  color: #2d3748;
  font-size: 14px;
}

.department-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.dept-item {
  display: flex;
  align-items: center;
  gap: 16px;
}

.dept-info {
  flex: 0 0 120px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.dept-name {
  font-weight: 500;
  color: #2c3e50;
}

.dept-count {
  font-size: 12px;
  color: #718096;
}

.progress-bar {
  flex: 1;
  height: 8px;
  background: #e2e8f0;
  border-radius: 4px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.progress-success {
  background: linear-gradient(90deg, #48bb78 0%, #68d391 100%);
}

.progress-warning {
  background: linear-gradient(90deg, #ed8936 0%, #f6ad55 100%);
}

.progress-exception {
  background: linear-gradient(90deg, #f56565 0%, #fc8181 100%);
}

.dept-percentage {
  flex: 0 0 50px;
  text-align: right;
  font-weight: 600;
  color: #4a5568;
  font-size: 14px;
}

@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .table-header,
  .table-row {
    grid-template-columns: 1fr 1fr;
  }
  
  .header-cell:nth-child(3),
  .header-cell:nth-child(4),
  .cell:nth-child(3),
  .cell:nth-child(4) {
    display: none;
  }
}
</style>