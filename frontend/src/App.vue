<script setup>
import ConquistaToast from '@/componentes/ConquistaToast.vue'
import StatusApi from '@/componentes/StatusApi.vue'
import MoedaSeletor from '@/componentes/MoedaSeletor.vue'
</script>

<template>
  <header class="topo">
    <div class="interno">
      <RouterLink to="/inicio" class="logo">
        STEAM<b>AGENT</b>
      </RouterLink>
      <nav>
        <RouterLink to="/inicio">Início</RouterLink>
        <RouterLink to="/jogos">Explorar jogos</RouterLink>
        <RouterLink to="/ferramentas">Ferramentas</RouterLink>
      </nav>
      <MoedaSeletor />
      <StatusApi />
    </div>
  </header>

  <main class="conteudo">
    <RouterView />
  </main>

  <ConquistaToast />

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
.logo { color: #fff; text-decoration: none; font-size: 1.35rem; letter-spacing: 0.1em; white-space: nowrap; }
.logo b { color: var(--destaque); font-weight: 700; }
nav { display: flex; gap: 1.8rem; flex: 1; height: 100%; }
nav a {
  display: flex;
  align-items: center;
  gap: 0.45rem;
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

@media (max-width: 860px) {
  .interno { gap: 1rem; }
  nav { gap: 1.1rem; }
  nav a { font-size: 0.82rem; }
}

/* Celular: logo + moeda + API na primeira linha, menu inteiro na segunda (rola de lado se precisar). */
@media (max-width: 640px) {
  .interno { flex-wrap: wrap; height: auto; padding: 0.6rem 1rem 0; gap: 0.6rem; }
  .logo { font-size: 1.1rem; flex: 1; }
  nav { order: 3; flex-basis: 100%; height: 42px; gap: 1.2rem; overflow-x: auto; scrollbar-width: none; }
  nav::-webkit-scrollbar { display: none; }
  nav a { white-space: nowrap; font-size: 0.78rem; }
  .conteudo { padding: 1.2rem 1rem 6rem; }
}
</style>
