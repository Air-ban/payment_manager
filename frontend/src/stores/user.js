import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../utils/api'

export const useUserStore = defineStore('user', () => {
  const userInfo = ref(null)
  const token = ref(localStorage.getItem('token'))

  const isAuthenticated = computed(() => !!token.value)

  const login = async (username, password) => {
    try {
      const response = await api.post('/token', {
        username,
        password
      }, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded'
        }
      })
      
      token.value = response.data.access_token
      localStorage.setItem('token', token.value)
      
      // 获取用户信息
      await getUserInfo()
      
      return { success: true }
    } catch (error) {
      return { success: false, message: error.response?.data?.detail || '登录失败' }
    }
  }

  const getUserInfo = async () => {
    try {
      const response = await api.get('/users/me')
      userInfo.value = response.data
    } catch (error) {
      console.error('获取用户信息失败:', error)
    }
  }

  const logout = () => {
    userInfo.value = null
    token.value = null
    localStorage.removeItem('token')
  }

  return {
    userInfo,
    token,
    isAuthenticated,
    login,
    getUserInfo,
    logout
  }
})