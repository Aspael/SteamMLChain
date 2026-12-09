<script setup>
import StatusApi from '@/componentes/StatusApi.vue'
import MoedaSeletor from '@/componentes/MoedaSeletor.vue'
import Icone from '@/componentes/Icone.vue'
</script>

<template>
  <header class="topo">
    <div class="interno">
      <RouterLink to="/inicio" class="logo">
        STEAM<b>AGENT</b>
      </RouterLink>
      <nav>
        <RouterLink to="/inicio"><Icone nome="casa" :tamanho="17" /> Início</RouterLink>
        <RouterLink to="/jogos"><Icone nome="banco" :tamanho="17" /> Explorar jogos</RouterLink>
        <RouterLink to="/ferramentas"><Icone nome="maleta" :tamanho="17" /> Ferramentas</RouterLink>
      </nav>
      <MoedaSeletor />
      <StatusApi />
    </div>
  </header>

  <main class="conteudo">
    <RouterView />
  </main>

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

@media (max-width: 700px) {
  .interno { gap: 1rem; }
  .logo { font-size: 1.1rem; }
  nav { gap: 1rem; }
  nav a { font-size: 0.8rem; }
}
</style>
