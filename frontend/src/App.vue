<script setup>
import StatusApi from '@/componentes/StatusApi.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
</script>

<template>
  <header class="topo">
    <div class="interno">
      <RouterLink to="/" class="logo">
        <span class="logo-icone">◈</span>
        <span>STEAM<b>AGENT</b></span>
      </RouterLink>
      <nav>
        <RouterLink to="/chat">Chat</RouterLink>
        <RouterLink to="/jogos">Jogos</RouterLink>
        <RouterLink to="/previsao">Previsão</RouterLink>
      </nav>
      <StatusApi />
    </div>
  </header>

  <main class="conteudo">
    <RouterView />
  </main>

  <OrquestradorPainel />
</template>

<style scoped>
.topo {
  background: var(--fundo-topo);
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.5);
  position: sticky;
  top: 0;
  z-index: 40;
}
.interno {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 2.5rem;
  padding: 0 1.5rem;
  height: 64px;
}
.logo { display: flex; align-items: center; gap: 0.5rem; color: #fff; text-decoration: none; font-size: 1.3rem; letter-spacing: 0.08em; }
.logo b { color: var(--destaque); font-weight: 700; }
.logo-icone { font-size: 1.6rem; color: var(--destaque); text-shadow: 0 0 10px rgba(102, 192, 244, 0.6); }
nav { display: flex; gap: 1.8rem; flex: 1; height: 100%; }
nav a {
  display: flex;
  align-items: center;
  color: #dcdedf;
  text-decoration: none;
  text-transform: uppercase;
  font-size: 0.95rem;
  letter-spacing: 0.06em;
  border-bottom: 3px solid transparent;
  transition: color 0.15s;
}
nav a:hover { color: #fff; }
nav a.router-link-active { color: var(--destaque); border-bottom-color: var(--destaque); }
.conteudo { max-width: 1200px; margin: 0 auto; padding: 2rem 1.5rem 8rem; }

@media (max-width: 700px) {
  .interno { gap: 1rem; }
  .logo span:last-child { display: none; }
  nav { gap: 1rem; }
}
</style>
