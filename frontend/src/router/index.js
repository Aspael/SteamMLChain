import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/inicio' },
  { path: '/inicio', name: 'inicio', component: () => import('@/paginas/inicio/InicioPagina.vue') },
  { path: '/jogos', name: 'jogos', component: () => import('@/paginas/jogos/JogosPagina.vue') },
  { path: '/ferramentas', name: 'ferramentas', component: () => import('@/paginas/ferramentas/FerramentasPagina.vue') },
  { path: '/ferramentas/previsao', name: 'previsao', component: () => import('@/paginas/previsao/PrevisaoPagina.vue') },
  { path: '/ferramentas/comparar', name: 'comparar', component: () => import('@/paginas/comparar/CompararPagina.vue') },
  { path: '/ferramentas/agentes', name: 'agentes', component: () => import('@/paginas/agentes/AgentesPagina.vue') },
  // Endereços antigos
  { path: '/previsao', redirect: (to) => ({ path: '/ferramentas/previsao', query: to.query }) },
  { path: '/chat', redirect: '/ferramentas/agentes' },
  { path: '/:caminho(.*)*', redirect: '/inicio' },
]

export default createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})
