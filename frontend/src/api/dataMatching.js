import api from '../utils/api'

// 数据匹配查询
export const dataMatchingApi = (params) => {
  return api.get('/data-matching', { params })
}

// 获取数据匹配的筛选选项
export const dataMatchingFiltersApi = () => {
  return api.get('/data-matching/filters')
}

// 获取数据匹配的统计信息
export const dataMatchingStatisticsApi = (params) => {
  return api.get('/data-matching/statistics', { params })
}

// 导出数据匹配结果
export const dataMatchingExportApi = (params) => {
  return api.get('/data-matching/export', {
    params,
    responseType: 'blob' // 重要：设置响应类型为blob以处理文件下载
  })
}