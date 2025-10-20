<template>
  <div class="login-container">
    <div class="login-background">
      <div class="login-card">
        <div class="card-header">
          <div class="logo-section">
            <div class="logo-circle">
              <el-icon class="logo-icon"><Money /></el-icon>
            </div>
            <h1 class="platform-title">工资结算平台</h1>
            <p class="platform-subtitle">智能薪资管理专家</p>
          </div>
        </div>
        
        <div class="card-body">
          <el-form 
            :model="loginForm" 
            :rules="rules" 
            ref="loginFormRef" 
            label-width="0"
            class="login-form"
            @keyup.enter="handleLogin"
          >
            <div class="form-row">
              <div class="input-col">
                <el-form-item prop="username">
                  <div class="custom-input-wrapper">
                    <el-icon class="input-prefix"><User /></el-icon>
                    <el-input
                      v-model="loginForm.username"
                      placeholder="用户名"
                      class="custom-input"
                      size="large"
                      clearable
                    />
                  </div>
                </el-form-item>
              </div>
              
              <div class="input-col">
                <el-form-item prop="password">
                  <div class="custom-input-wrapper">
                    <el-icon class="input-prefix"><Lock /></el-icon>
                    <el-input
                      v-model="loginForm.password"
                      type="password"
                      placeholder="密码"
                      class="custom-input"
                      size="large"
                      show-password
                    />
                  </div>
                </el-form-item>
              </div>
              
              <div class="button-col">
                <el-form-item>
                  <el-button
                    type="primary"
                    class="submit-button"
                    :loading="loading"
                    @click="handleLogin"
                    :disabled="!loginForm.username || !loginForm.password"
                    size="large"
                  >
                    <span class="button-text" v-if="!loading">登录</span>
                    <span class="button-text" v-else>登录中...</span>
                  </el-button>
                </el-form-item>
              </div>
            </div>
          </el-form>
        </div>
        
        <div class="card-footer">
          <div class="divider">
            <span class="divider-text">工资量级结算系统</span>
          </div>
        </div>
      </div>
      
      <div class="background-decoration">
        <div class="circle circle-1"></div>
        <div class="circle circle-2"></div>
        <div class="circle circle-3"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Money } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()

const loginFormRef = ref()
const loading = ref(false)

const loginForm = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  if (!loginFormRef.value) return
  
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const result = await userStore.login(loginForm.username, loginForm.password)
        if (result.success) {
          ElMessage.success('登录成功')
          router.push('/dashboard')
        } else {
          ElMessage.error(result.message)
        }
      } finally {
        loading.value = false
      }
    }
  })
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: #ffffff;
  position: relative;
}

.login-background {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 420px;
  padding: 20px;
}

.login-card {
  background: #ffffff;
  border-radius: 24px;
  padding: 40px 32px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
  border: 1px solid #f0f0f0;
  animation: fadeInUp 0.8s ease-out;
  position: relative;
  z-index: 2;
  width: 100%;
  max-width: 420px;
  margin: 0 auto;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(40px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.card-header {
  text-align: center;
  margin-bottom: 32px;
}

.logo-section {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.logo-circle {
  width: 70px;
  height: 70px;
  background: #409eff;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  margin-bottom: 16px;
  box-shadow: 0 4px 15px rgba(64, 158, 255, 0.3);
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0% {
    transform: scale(1);
    box-shadow: 0 8px 20px rgba(102, 126, 234, 0.3);
  }
  50% {
    transform: scale(1.05);
    box-shadow: 0 12px 30px rgba(102, 126, 234, 0.4);
  }
  100% {
    transform: scale(1);
    box-shadow: 0 8px 20px rgba(102, 126, 234, 0.3);
  }
}

.logo-icon {
  font-size: 36px;
  color: white;
}

.platform-title {
  margin: 0 0 8px 0;
  color: #2c3e50;
  font-size: 24px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.platform-subtitle {
  margin: 0;
  color: #7f8c8d;
  font-size: 14px;
  font-weight: 400;
  opacity: 0.8;
}

.card-body {
  margin-bottom: 24px;
}

.login-form {
  width: 100%;
}

.form-row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  flex-wrap: nowrap;
}

.input-col {
  flex: 1;
  min-width: 0;
}

.button-col {
  flex-shrink: 0;
  width: auto;
}

.custom-input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.input-prefix {
  position: absolute;
  left: 16px;
  color: #6c757d;
  font-size: 16px;
  z-index: 1;
  transition: all 0.3s ease;
}

.custom-input {
  background: #ffffff;
  border: 2px solid #e1e4e8;
  border-radius: 12px;
  padding-left: 48px !important;
  font-size: 15px;
  transition: all 0.3s ease;
  height: 46px !important;
  width: 100%;
  box-sizing: border-box;
  font-family: inherit;
  color: #2c3e50;
}

.custom-input:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
  transform: translateY(-1px);
}

.custom-input:focus {
  border-color: #409eff;
  box-shadow: 0 0 0 3px rgba(64, 158, 255, 0.2), 0 4px 12px rgba(64, 158, 255, 0.15);
  outline: none;
  transform: translateY(-1px);
}

.custom-input:focus + .input-prefix,
.custom-input-wrapper:focus-within .input-prefix {
  color: #409eff;
  transform: scale(1.05);
}

.submit-button {
  width: 100%;
  background: #409eff;
  border: none;
  border-radius: 12px;
  font-size: 16px;
  font-weight: 600;
  padding: 12px 20px;
  transition: all 0.3s ease;
  height: 46px;
  position: relative;
  overflow: hidden;
}

.submit-button:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
  background: #66b1ff;
}

.submit-button:active {
  transform: translateY(0);
  box-shadow: 0 2px 10px rgba(102, 126, 234, 0.3);
}

.submit-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
  box-shadow: none;
}

.button-text {
  position: relative;
  z-index: 1;
}

.submit-button::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
  transition: left 0.5s;
}

.submit-button:hover::before {
  left: 100%;
}

.card-footer {
  text-align: center;
}

.divider {
  position: relative;
  text-align: center;
  margin: 0;
}

.divider::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 0;
  right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, #ddd, transparent);
}

.divider-text {
  position: relative;
  background: rgba(255, 255, 255, 0.95);
  padding: 0 16px;
  color: #95a5a6;
  font-size: 12px;
  font-weight: 500;
}

.background-decoration {
  display: none;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .form-row {
    flex-direction: column;
    gap: 16px;
  }
  
  .input-col,
  .button-col {
    width: 100%;
    flex: none;
  }
  
  .submit-button {
    width: 100%;
  }
  
  .login-card {
    padding: 32px 24px;
    border-radius: 20px;
    margin: 10px;
  }
  
  .platform-title {
    font-size: 20px;
  }
  
  .logo-circle {
    width: 60px;
    height: 60px;
    margin-bottom: 12px;
  }
  
  .logo-icon {
    font-size: 28px;
  }
  
  .custom-input {
    height: 46px !important;
    font-size: 14px;
    padding-left: 42px !important;
  }
  
  .submit-button {
    height: 46px;
    font-size: 15px;
    padding: 12px 16px;
  }
  
  .input-prefix {
    font-size: 14px;
    left: 14px;
  }
}

@media (max-width: 480px) {
  .login-card {
    padding: 24px 20px;
  }
  
  .platform-title {
    font-size: 18px;
  }
  
  .platform-subtitle {
    font-size: 12px;
  }
  
  .custom-input {
    height: 44px !important;
    font-size: 14px;
  }
  
  .submit-button {
    height: 44px;
    font-size: 14px;
  }
}
</style>