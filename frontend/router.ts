import { createRouter, createWebHistory } from 'vue-router'
import HomePage from './pages/HomePage.vue'
import LoginPage from './pages/LoginPage.vue'
import AdminPage from './pages/AdminPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: HomePage },
    { path: '/login/', component: LoginPage },
    { path: '/admin/', component: AdminPage, meta: { requiresAuth: true } },
  ],
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAuth) return

  try {
    const response = await fetch('/api/auth/me', { cache: 'no-store' })
    if (response.status === 401) return '/login/'
    if (!response.ok) return { path: '/login/', query: { authError: 'unavailable' } }
  } catch {
    return { path: '/login/', query: { authError: 'unavailable' } }
  }
})

export default router