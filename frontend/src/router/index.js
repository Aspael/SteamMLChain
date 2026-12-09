import { createRouter, createWebHistory } from 'vue-router'

// O chat não é mais uma página: fica no widget flutuante (componentes/ChatAgentes.vue).
const routes = [
  { path: '/', redirect: '/jogos' },
  { path: '/chat', redirect: '/jogos' },
  { path: '/jogos', name: 'jogos', component: () => import('@/paginas/jogos/JogosPagina.vue') },
  { path: '/previsao', name: 'previsao', component: () => import('@/paginas/previsao/PrevisaoPagina.vue') },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
