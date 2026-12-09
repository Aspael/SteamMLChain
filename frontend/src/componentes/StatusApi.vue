<script setup>
// Dois indicadores no topo: a API (globo) e o modelo de IA dos agentes (chip).
// Verde = conectado, vermelho = sem conexão. Clicar testa de novo e mostra o resultado.
import { computed, onMounted, reactive, ref } from 'vue'
import { statusLlm, verificarSaude } from '@/servicos/api'
import Icone from '@/componentes/Icone.vue'

const api = reactive({ status: 'verificando', ms: null })
const ia = reactive({ status: 'verificando', ms: null, modelo: '', detalhe: '' })
const balao = ref(null) // 'api' | 'ia' | null

async function testarApi() {
  api.status = 'verificando'
  const inicio = performance.now()
  try {
    await verificarSaude()
    api.status = 'online'
  } catch {
    api.status = 'offline'
  }
  api.ms = Math.round(performance.now() - inicio)
}

async function testarIa(forcar = false) {
  ia.status = 'verificando'
  try {
    const r = await statusLlm(forcar)
    ia.modelo = (r.modelo || '').replace(/^[a-z]+:/, '')
    ia.ms = r.ms ?? null
    ia.detalhe = r.detalhe || ''
    ia.status = r.conectado ? 'online' : 'offline'
  } catch (erro) {
    ia.detalhe = erro.message
    ia.status = 'offline'
  }
}

async function testar(qual) {
  if ((qual === 'api' ? api : ia).status === 'verificando') return
  await (qual === 'api' ? testarApi() : testarIa(true))
  balao.value = qual
  setTimeout(() => { if (balao.value === qual) balao.value = null }, 4000)
}

const textoApi = computed(() => ({
  verificando: 'Testando conexão com a API...',
  online: `API conectada (${api.ms} ms)`,
  offline: 'API sem conexão',
}[api.status]))

const textoIa = computed(() => ({
  verificando: 'Testando o modelo de IA...',
  online: `Modelo de IA conectado${ia.modelo ? ` (${ia.modelo})` : ''}`,
  offline: `Modelo de IA sem conexão${ia.detalhe ? `: ${ia.detalhe}` : ''}`,
}[ia.status]))

onMounted(async () => {
  await testarApi()
  if (api.status === 'online') testarIa()
  else ia.status = 'offline'
})
</script>

<template>
  <span class="status">
    <button
      type="button" class="indicador" :class="api.status" :title="`${textoApi}. Clique para testar de novo.`"
      :aria-label="textoApi" @click="testar('api')"
    >
      <Icone nome="globo" :tamanho="20" />
      <i class="ponto" />
    </button>
    <button
      type="button" class="indicador" :class="ia.status" :title="`${textoIa}. Clique para testar de novo.`"
      :aria-label="textoIa" @click="testar('ia')"
    >
      <Icone nome="chip" :tamanho="20" />
      <i class="ponto" />
    </button>
    <Transition name="aviso">
      <span v-if="balao" class="balao" :class="balao === 'api' ? api.status : ia.status">
        {{ balao === 'api' ? textoApi : textoIa }}
      </span>
    </Transition>
  </span>
</template>

<style scoped>
.status { position: relative; display: inline-flex; gap: 0.3rem; }
.indicador {
  position: relative; display: grid; place-items: center; width: 38px; height: 38px; border-radius: 50%; cursor: pointer;
  background: rgba(255, 255, 255, 0.05); border: 1px solid transparent; transition: background 0.15s, border-color 0.15s;
}
.indicador:hover { background: rgba(255, 255, 255, 0.1); border-color: currentColor; }
.ponto { position: absolute; right: 6px; bottom: 6px; width: 9px; height: 9px; border-radius: 50%; background: currentColor; box-shadow: 0 0 6px currentColor; border: 2px solid var(--fundo-topo); }
.online { color: var(--verde); }
.offline { color: var(--vermelho); }
.verificando { color: var(--texto-fraco); }
.indicador.verificando .icone { animation: gira 1.2s linear infinite; }
@keyframes gira { to { transform: rotate(360deg); } }
.balao {
  position: absolute; top: calc(100% + 10px); right: 0; max-width: 340px; padding: 0.45rem 0.7rem; border-radius: 8px;
  font-size: 0.78rem; line-height: 1.4; background: #1e2a38; border: 1px solid currentColor; box-shadow: 0 8px 20px rgba(0, 0, 0, 0.5);
}
.aviso-enter-active, .aviso-leave-active { transition: opacity 0.2s; }
.aviso-enter-from, .aviso-leave-to { opacity: 0; }
</style>
