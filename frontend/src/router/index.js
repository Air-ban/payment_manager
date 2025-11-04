import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue')
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('../views/Dashboard.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/upload',
    name: 'Upload',
    component: () => import('../views/Upload.vue'),
    meta: { requiresAuth: true, requiresLeader: true }
  },
  {
    path: '/salary-records',
    name: 'SalaryRecords',
    component: () => import('../views/SalaryRecords.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/projects',
    name: 'Projects',
    component: () => import('../views/Projects.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/users',
    name: 'Users',
    component: () => import('../views/Users.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/departments',
    name: 'Departments',
    component: () => import('../views/Departments.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('../views/Settings.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/summary',
    name: 'Summary',
    component: () => import('../views/Summary.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/data-management',
    name: 'DataManagement',
    component: () => import('../views/DataManagement.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/pending-records',
    name: 'PendingRecords',
    component: () => import('../views/PendingRecords.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/employee-level-rates',
    name: 'EmployeeLevelRates',
    component: () => import('../views/EmployeeLevelRates.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/worker-data-upload',
    name: 'WorkerDataUpload',
    component: () => import('../views/WorkerDataUpload.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/acceptance-data-upload',
    name: 'AcceptanceDataUpload',
    component: () => import('../views/AcceptanceDataUpload.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/company-settlement-upload',
    name: 'CompanySettlementUpload',
    component: () => import('../views/CompanySettlementUpload.vue'),
    meta: { requiresAuth: true, requiresLeader: true }
  },
  {
    path: '/customer-settlement-cycle',
    name: 'CustomerSettlementCycle',
    component: () => import('../views/CustomerSettlementCycle.vue'),
    meta: { requiresAuth: true, requiresLeader: true }
  },
  {
    path: '/customer-data',
    name: 'CustomerData',
    component: () => import('../views/CustomerData.vue'),
    meta: { requiresAuth: true, requiresLeader: true }
  },
  {
    path: '/data-matching',
    name: 'DataMatching',
    component: () => import('../views/DataMatching.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/',
    redirect: '/login'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  
  if (to.meta.requiresAuth && !userStore.isAuthenticated) {
    next('/login')
  } else if (to.meta.requiresAdmin && userStore.userInfo?.role !== 'admin') {
    next('/dashboard')
  } else if (to.meta.requiresLeader && !userStore.userInfo?.is_leader && userStore.userInfo?.role !== 'admin') {
    next('/dashboard')
  } else {
    next()
  }
})

export default router