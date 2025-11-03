import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  { path: '/', name: 'dashboard', component: () => import('./pages/Dashboard.vue') },
  { path: '/options', name: 'options', component: () => import('./pages/Options.vue') },
  {
    path: '/strategy',
    name: 'strategy',
    component: () => import('./pages/Strategy.vue'),
    children: [
      { path: '', redirect: '/strategy/short' },
      { path: 'long', name: 'strategy-long', component: () => import('./pages/StrategyLong.vue') },
      { path: 'short', name: 'strategy-short', component: () => import('./pages/StrategyShort.vue') },
    ],
  },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
})


