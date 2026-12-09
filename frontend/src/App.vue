<script setup>
import StatusApi from '@/componentes/StatusApi.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import ChatAgentes from '@/componentes/ChatAgentes.vue'
import Icone from '@/componentes/Icone.vue'
</script>

<template>
  <header class="topo">
    <div class="interno">
      <RouterLink to="/" class="logo">
        <span class="logo-icone"><Icone nome="controle" :tamanho="22" /></span>
        <span class="logo-texto">STEAM<b>AGENT</b></span>
      </RouterLink>
      <nav>
        <RouterLink to="/jogos"><Icone nome="loja" :tamanho="17" /> Loja de jogos</RouterLink>
        <RouterLink to="/previsao"><Icone nome="grafico" :tamanho="17" /> Previsão</RouterLink>
      </nav>
      <StatusApi />
    </div>
  </header>

  <main class="conteudo">
    <RouterView />
  </main>

  <OrquestradorPainel />
  <ChatAgentes />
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
.logo-icone {
  width: 38px; height: 38px; display: grid; place-items: center; border-radius: 50%;
  color: #fff; background: radial-gradient(circle at 30% 30%, #67c1f5, #1a5a85 70%);
  box-shadow: 0 0 12px rgba(102, 192, 244, 0.55), inset 0 0 0 2px rgba(255, 255, 255, 0.15);
}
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
  .logo-texto { display: none; }
  nav { gap: 1rem; }
}
</style>
