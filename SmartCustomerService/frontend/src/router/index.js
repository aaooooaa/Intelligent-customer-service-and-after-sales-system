import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue')
  },
  {
    path: '/user',
    component: () => import('../views/user/UserLayout.vue'),
    meta: { requiresAuth: true, role: 'user' },
    children: [
      { path: '', redirect: '/user/home' },
      { path: 'home', name: 'UserHome', component: () => import('../views/user/Home.vue') },
      { path: 'products', name: 'MyProducts', component: () => import('../views/user/MyProducts.vue') },
      { path: 'bind-product', name: 'BindProduct', component: () => import('../views/user/BindProduct.vue') },
      { path: 'repair-orders', name: 'MyRepairOrders', component: () => import('../views/user/MyRepairOrders.vue') },
      { path: 'chat', name: 'AIChat', component: () => import('../views/user/AIChat.vue') }
    ]
  },
  {
    path: '/admin',
    component: () => import('../views/admin/AdminLayout.vue'),
    meta: { requiresAuth: true, role: 'admin' },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', name: 'AdminDashboard', component: () => import('../views/admin/Dashboard.vue') },
      { path: 'products', name: 'ProductManage', component: () => import('../views/admin/ProductManage.vue') },
      { path: 'orders', name: 'OrderManage', component: () => import('../views/admin/OrderManage.vue') },
      { path: 'users', name: 'UserManage', component: () => import('../views/admin/UserManage.vue') }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  
  if (to.meta.requiresAuth && !userStore.token) {
    next('/login')
  } else if (to.meta.role && userStore.userInfo?.role !== to.meta.role) {
    next('/login')
  } else {
    next()
  }
})

export default router
