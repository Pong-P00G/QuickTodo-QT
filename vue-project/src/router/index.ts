import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior() {
    return { top: 0 }
  },
  routes: [
    {
      path: '/',
      name: 'landing',
      component: () => import('../views/LandingPage.vue'),
    },
    {
      path: '/auth',
      name: 'auth',
      component: () => import('../views/AuthPage.vue'),
    },
    {
      path: '/home',
      name: 'home',
      component: () => import('../views/HomePage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/garden',
      component: () => import('../layouts/GardenLayout.vue'),
      children: [
        {
          path: '',
          name: 'garden-landing',
          component: () => import('../views/gardens/GardenLandingPage.vue'),
        },
        {
          path: 'browse',
          name: 'garden-browse',
          component: () => import('../views/gardens/Browse.vue'),
        },
        {
          path: 'world',
          name: 'garden-world',
          component: () => import('../views/gardens/World.vue'),
          meta: { requiresAuth: true },
        },
        {
          path: 'garden',
          name: 'garden-home',
          component: () => import('../views/gardens/Garden.vue'),
          meta: { requiresAuth: true },
        },
        {
          path: 'inventory',
          name: 'garden-inventory',
          component: () => import('../views/gardens/Inventory.vue'),
          meta: { requiresAuth: true },
        },
        {
          path: 'shop',
          name: 'garden-shop',
          component: () => import('../views/gardens/Shop.vue'),
          meta: { requiresAuth: true },
        },
        {
          path: 'story',
          name: 'garden-story',
          component: () => import('../views/gardens/Story.vue'),
          meta: { requiresAuth: true },
        },
      ],
    },
    {
      path: '/calendar',
      name: 'calendar',
      component: () => import('../views/CalendarPage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/habits',
      name: 'habits',
      component: () => import('../views/HabitsPage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/templates',
      name: 'templates',
      component: () => import('../views/TemplatesPage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/inbox',
      name: 'inbox',
      component: () => import('../views/InboxPage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/projects',
      name: 'projects',
      component: () => import('../views/ProjectsPage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/insights',
      name: 'insights',
      component: () => import('../views/InsightsPage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/reminders',
      name: 'reminders',
      component: () => import('../views/RemindersPage.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/profile',
      name: 'profile',
      component: () => import('../views/ProfilePage.vue'),
      meta: { requiresAuth: true },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.initialized) await auth.init()

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'auth', query: { next: to.fullPath } }
  }
  if (to.name === 'auth' && auth.isAuthenticated) {
    return { name: 'home' }
  }
  return true
})

export default router
