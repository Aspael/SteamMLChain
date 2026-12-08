<script setup>
import StatusApi from '@/componentes/StatusApi.vue'
</script>

<template>
  <header class="topo">
    <strong>Steam Agent</strong>
    <nav>
      <RouterLink to="/chat">Chat</RouterLink>
      <RouterLink to="/jogos">Jogos</RouterLink>
      <RouterLink to="/previsao">Previsão</RouterLink>
    </nav>
    <StatusApi />
  </header>
  <main class="conteudo">
    <RouterView />
  </main>
</template>

<style scoped>
.topo { display: flex; align-items: center; gap: 1.5rem; padding: 1rem 2rem; border-bottom: 1px solid #2a3441; }
nav { display: flex; gap: 1rem; flex: 1; }
nav a { color: #c7d5e0; text-decoration: none; }
nav a.router-link-active { color: #66c0f4; }
.conteudo { padding: 2rem; }
</style>
