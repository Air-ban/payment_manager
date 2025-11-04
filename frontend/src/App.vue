<template>
  <div id="app">
    <el-container>
      <el-aside width="200px" v-if="userStore.isAuthenticated && $route.path !== '/login'">
        <div class="sidebar-header">
          <h3>工资结算平台</h3>
          <div class="user-info">
            <span class="username">{{ userStore.userInfo?.username }}</span>
            <el-button type="text" @click="logout" class="logout-btn">
              <el-icon><SwitchButton /></el-icon>
              退出
            </el-button>
          </div>
        </div>
        <el-menu
          :default-active="$route.path"
          router
          background-color="#f8f9fa"
          text-color="#495057"
          active-text-color="#4a90e2"
        >
          <el-menu-item index="/dashboard">
            <el-icon><DataAnalysis /></el-icon>
            <span>仪表盘</span>
          </el-menu-item>
          <el-menu-item index="/upload" v-if="userStore.userInfo?.is_leader || userStore.userInfo?.role === 'admin'">
            <el-icon><Upload /></el-icon>
            <span>数据上传</span>
          </el-menu-item>
          <el-menu-item index="/company-settlement-upload" v-if="userStore.userInfo?.is_leader || userStore.userInfo?.role === 'admin'">
            <el-icon><Upload /></el-icon>
            <span>公司结算</span>
          </el-menu-item>
          <el-menu-item index="/customer-settlement-cycle" v-if="userStore.userInfo?.is_leader || userStore.userInfo?.role === 'admin'">
            <el-icon><Calendar /></el-icon>
            <span>客户结算周期</span>
          </el-menu-item>
          <el-menu-item index="/customer-data" v-if="userStore.userInfo?.is_leader || userStore.userInfo?.role === 'admin'">
            <el-icon><Files /></el-icon>
            <span>客户数据</span>
          </el-menu-item>
          <el-menu-item index="/data-matching" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Connection /></el-icon>
            <span>查询匹配</span>
          </el-menu-item>
          <el-menu-item index="/salary-records">
            <el-icon><Document /></el-icon>
            <span>薪资记录</span>
          </el-menu-item>
          <el-menu-item index="/projects" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Setting /></el-icon>
            <span>项目管理</span>
          </el-menu-item>
          <el-menu-item index="/users" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
          <el-menu-item index="/departments" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><OfficeBuilding /></el-icon>
            <span>部门管理</span>
          </el-menu-item>
          <el-menu-item index="/settings" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Setting /></el-icon>
            <span>系统设置</span>
          </el-menu-item>
          <el-menu-item index="/pending-records" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Clock /></el-icon>
            <span>待处理记录</span>
          </el-menu-item>
          <el-menu-item index="/employee-level-rates" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Tools /></el-icon>
            <span>等级单价</span>
          </el-menu-item>
          <el-menu-item index="/worker-data-upload" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Upload /></el-icon>
            <span>作业人员数据</span>
          </el-menu-item>
          <el-menu-item index="/acceptance-data-upload" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Upload /></el-icon>
            <span>验收数据上传</span>
          </el-menu-item>
          <el-menu-item index="/summary" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><Download /></el-icon>
            <span>汇总下载</span>
          </el-menu-item>
          <el-menu-item index="/data-management" v-if="userStore.userInfo?.role === 'admin'">
            <el-icon><FolderOpened /></el-icon>
            <span>数据管理</span>
          </el-menu-item>
        </el-menu>
      </el-aside>
      <el-main :style="{ marginLeft: userStore.isAuthenticated && $route.path !== '/login' ? '200px' : '0' }">
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { useUserStore } from './stores/user'
import { useRouter } from 'vue-router'
import { SwitchButton, DataAnalysis, Upload, Document, Setting, User, Download, OfficeBuilding, Clock, Tools, Files, Connection, Calendar, FolderOpened } from '@element-plus/icons-vue'
import { onMounted } from 'vue'

const userStore = useUserStore()
const router = useRouter()

// 初始化用户状态
onMounted(async () => {
  if (userStore.isAuthenticated && !userStore.userInfo) {
    try {
      await userStore.getUserInfo()
    } catch (error) {
      console.error('初始化用户信息失败:', error)
      userStore.logout()
      router.push('/login')
    }
  }
})

const logout = () => {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.sidebar-header {
  padding: 20px 15px;
  border-bottom: 1px solid #e8ecef;
  background: #ffffff;
}

.sidebar-header h3 {
  margin: 0 0 15px 0;
  color: #2c3e50;
  font-size: 16px;
  font-weight: 600;
  text-align: center;
}

.user-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.username {
  font-size: 14px;
  color: #495057;
  font-weight: 500;
}

.logout-btn {
  font-size: 12px;
  color: #6c757d;
  padding: 4px 8px;
  border-radius: 4px;
  transition: all 0.3s ease;
}

.logout-btn:hover {
  color: #dc3545;
  background: rgba(220, 53, 69, 0.1);
}

.el-aside {
  background: #f8f9fa;
  border-right: 1px solid #e8ecef;
  min-height: 100vh;
}

.el-menu {
  border-right: none;
}

.el-main {
  background: #ffffff;
  min-height: 100vh;
  padding: 0;
  transition: margin-left 0.3s ease;
}
</style>