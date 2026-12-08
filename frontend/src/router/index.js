import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/chat' },
  { path: '/chat', name: 'chat', component: () => import('@/paginas/chat/ChatPagina.vue') },
  { path: '/jogos', name: 'jogos', component: () => import('@/paginas/jogos/JogosPagina.vue') },
  { path: '/previsao', name: 'previsao', component: () => import('@/paginas/previsao/PrevisaoPagina.vue') },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
