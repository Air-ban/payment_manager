import axios from 'axios'
import { useUserStore } from '../stores/user'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    const userStore = useUserStore()
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    if (error.response?.status === 401) {
      const userStore = useUserStore()
      userStore.logout()
      window.location.href = '/login'
      ElMessage.error('登录已过期，请重新登录')
    } else if (error.response?.data?.detail) {
      ElMessage.error(error.response.data.detail)
    } else {
      ElMessage.error('请求失败，请稍后重试')
    }
    return Promise.reject(error)
  }
)

export default api

// 公司结算数据相关API
export const companySettlementApi = {
  // 上传公司结算数据
  uploadData: (formData) => {
    return api.post('/upload-company-settlement-data', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 获取公司结算数据列表
  getData: (params) => {
    return api.get('/company-settlement-data', { params })
  },

  // 获取筛选选项
  getFilters: () => {
    return api.get('/company-settlement-data/filters')
  }
}

// 客户结算周期相关API
export const customerSettlementCycleApi = {
  // 上传客户结算周期数据
  uploadData: (formData) => {
    return api.post('/upload-customer-settlement-cycle', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 获取客户结算周期数据列表
  getData: (params) => {
    return api.get('/customer-settlement-cycle', { params })
  },

  // 获取筛选选项
  getFilters: () => {
    return api.get('/customer-settlement-cycle/filters')
  }
}

// 数据管理相关API
export const dataManagementApi = {
  // 获取数据统计信息
  getStats: (dataType) => {
    return api.post('/data-management/stats', { data_type: dataType })
  },

  // 获取数据记录列表
  getRecords: (params) => {
    return api.get('/data-management/records', { params })
  },

  // 批量删除记录
  batchDelete: (dataType, recordIds) => {
    return api.post('/data-management/batch-delete', {
      data_type: dataType,
      record_ids: recordIds
    })
  },

  // 清空所有数据
  clearAll: (dataType) => {
    return api.post('/data-management/clear-all', {
      data_type: dataType,
      confirm: true
    })
  }
}