<script setup>
// Símbolo de internet com a cor do estado da API. Clicar testa a conexão de novo.
// No plano gratuito do Render a API dorme; a primeira resposta pode demorar.
import { computed, onMounted, ref } from 'vue'
import { verificarSaude } from '@/servicos/api'
import Icone from '@/componentes/Icone.vue'

const status = ref('verificando') // 'verificando' | 'online' | 'offline'
const tempo = ref(null)
const aviso = ref(false) // mostra o resultado por alguns segundos depois de um teste manual

async function testar(manual = false) {
  if (status.value === 'verificando' && manual) return
  status.value = 'verificando'
  const inicio = performance.now()
  try {
    await verificarSaude()
    status.value = 'online'
  } catch {
    status.value = 'offline'
  }
  tempo.value = Math.round(performance.now() - inicio)
  if (manual) {
    aviso.value = true
    setTimeout(() => { aviso.value = false }, 3500)
  }
}

const texto = computed(() => ({
  verificando: 'Testando conexão com a API...',
  online: `API conectada (${tempo.value} ms)`,
  offline: 'API sem conexão: as telas usam o modo DEMO',
}[status.value]))

onMounted(() => testar())
</script>

<template>
  <span class="status-api">
    <button
      type="button" class="globo" :class="status" :title="`${texto}. Clique para testar de novo.`"
      :aria-label="texto" @click="testar(true)"
    >
      <Icone nome="globo" :tamanho="20" />
      <i class="ponto" />
    </button>
    <Transition name="aviso">
      <span v-if="aviso" class="balao" :class="status">{{ texto }}</span>
    </Transition>
  </span>
</template>

<style scoped>
.status-api { position: relative; display: inline-flex; }
.globo {
  position: relative; display: grid; place-items: center; width: 38px; height: 38px; border-radius: 50%; cursor: pointer;
  background: rgba(255, 255, 255, 0.05); border: 1px solid transparent; transition: background 0.15s, border-color 0.15s;
}
.globo:hover { background: rgba(255, 255, 255, 0.1); border-color: currentColor; }
.ponto { position: absolute; right: 6px; bottom: 6px; width: 9px; height: 9px; border-radius: 50%; background: currentColor; box-shadow: 0 0 6px currentColor; border: 2px solid var(--fundo-topo); }
.online { color: var(--verde); }
.offline { color: var(--vermelho); }
.verificando { color: var(--texto-fraco); }
.verificando .icone { animation: gira 1.2s linear infinite; }
@keyframes gira { to { transform: rotate(360deg); } }
.balao {
  position: absolute; top: calc(100% + 10px); right: 0; white-space: nowrap; padding: 0.45rem 0.7rem; border-radius: 3px;
  font-size: 0.78rem; background: #1e2a38; border: 1px solid currentColor; box-shadow: 0 8px 20px rgba(0, 0, 0, 0.5);
}
.aviso-enter-active, .aviso-leave-active { transition: opacity 0.2s; }
.aviso-enter-from, .aviso-leave-to { opacity: 0; }
</style>
