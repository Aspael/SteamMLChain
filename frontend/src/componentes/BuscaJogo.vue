<script setup>
// Campo de busca com sugestões de jogos (API ou, se ela estiver fora do ar, os jogos de exemplo).
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import CapaJogo from '@/componentes/CapaJogo.vue'
import { jogosApi } from '@/servicos/api'
import { JOGOS_DEMO } from '@/servicos/dadosDemo'

const { t } = useI18n()

const props = defineProps({
  modelValue: { type: Object, default: null },
  rotulo: { type: String, default: '' }, // vazio = 'Jogo' no idioma atual
  cor: { type: String, default: 'var(--destaque)' },
})
const emit = defineEmits(['update:modelValue'])

const termo = ref('')
const opcoes = ref([])
const aberto = ref(false)
const buscando = ref(false)

let atraso
watch(termo, (t) => {
  clearTimeout(atraso)
  if (!t.trim()) { opcoes.value = []; return }
  atraso = setTimeout(() => buscar(t.trim()), 300)
})

async function buscar(t) {
  buscando.value = true
  try {
    const r = await jogosApi.listar({ busca: t, ordem: 'avaliacao', limite: 6, offset: 0 })
    opcoes.value = r.jogos
  } catch {
    opcoes.value = JOGOS_DEMO.filter((j) => j.nome.toLowerCase().includes(t.toLowerCase())).slice(0, 6)
  } finally {
    buscando.value = false
    aberto.value = true
  }
}

function fecharDepois() {
  setTimeout(() => { aberto.value = false }, 150)
}

function escolher(j) {
  emit('update:modelValue', j)
  termo.value = ''
  opcoes.value = []
  aberto.value = false
}
</script>

<template>
  <div class="busca-jogo" :style="{ '--cor': cor }">
    <span class="rotulo">{{ rotulo || t('busca.jogo') }}</span>

    <div v-if="props.modelValue" class="escolhido">
      <CapaJogo :jogo="props.modelValue" />
      <div class="info">
        <strong>{{ props.modelValue.nome }}</strong>
        <small>{{ t('busca.positivas', { ano: props.modelValue.ano, nota: props.modelValue.avaliacao }) }}</small>
        <button type="button" class="trocar" @click="emit('update:modelValue', null)">{{ t('busca.trocar') }}</button>
      </div>
    </div>

    <div v-else class="campo">
      
      <input v-model="termo" :placeholder="t('busca.placeholder')" @focus="aberto = opcoes.length > 0" @blur="fecharDepois" />
      <ul v-if="aberto" class="opcoes">
        <li v-if="buscando" class="vazio">{{ t('busca.buscando') }}</li>
        <li v-else-if="!opcoes.length" class="vazio">{{ t('busca.nenhum') }}</li>
        <li v-for="j in opcoes" :key="j.id">
          <button type="button" @mousedown.prevent="escolher(j)">
            <span>{{ j.nome }}</span>
            <small>{{ t('busca.positivas', { ano: j.ano, nota: j.avaliacao }) }}</small>
          </button>
        </li>
      </ul>
      <p class="ajuda">{{ t('busca.exemplo') }}</p>
    </div>
  </div>
</template>

<style scoped>
.busca-jogo { display: flex; flex-direction: column; gap: 0.5rem; }
.rotulo { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--cor); font-weight: 600; }
.campo { position: relative; }
.lupa { position: absolute; left: 0.7rem; top: 0.75rem; color: var(--texto-fraco); }
.campo input { width: 100%; padding-left: 2.2rem; }
.opcoes { position: absolute; z-index: 30; left: 0; right: 0; top: calc(100% - 1.2rem); list-style: none; margin: 0; padding: 0.3rem; background: #1e2a38; border: 1px solid var(--cor); border-radius: 3px; box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6); }
.opcoes button { width: 100%; display: flex; flex-direction: column; align-items: flex-start; gap: 0.1rem; padding: 0.45rem 0.6rem; background: none; border: none; color: var(--texto); text-align: left; cursor: pointer; border-radius: 2px; }
.opcoes button:hover { background: rgba(102, 192, 244, 0.12); }
.opcoes small { color: var(--texto-fraco); font-size: 0.72rem; }
.vazio { padding: 0.5rem 0.6rem; color: var(--texto-fraco); font-size: 0.82rem; }
.ajuda { margin: 0.35rem 0 0; font-size: 0.72rem; color: var(--texto-fraco); }
.escolhido {
  display: grid; grid-template-columns: 150px minmax(0, 1fr); align-items: stretch;
  border-radius: 4px; overflow: hidden; border: 1px solid var(--cor); background: rgba(0, 0, 0, 0.3);
  animation: escolhe 0.3s ease-out;
}
.info { display: flex; flex-direction: column; align-items: flex-start; justify-content: center; gap: 0.25rem; padding: 0.5rem 0.7rem; min-width: 0; }
.info strong { color: #fff; font-weight: 600; max-width: 100%; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.info small { font-size: 0.72rem; color: var(--texto-fraco); }
.escolhido :deep(.capa) { width: 100%; height: 100%; min-height: 70px; aspect-ratio: auto; }
@keyframes escolhe { from { opacity: 0; transform: scale(0.98); } }
@media (max-width: 400px) { .escolhido { grid-template-columns: 110px minmax(0, 1fr); } }
.trocar { display: inline-flex; align-items: center; gap: 0.3rem; background: none; border: 1px solid #3d4f63; color: var(--texto-fraco); border-radius: 2px; padding: 0.2rem 0.5rem; font-size: 0.72rem; cursor: pointer; }
.trocar:hover { border-color: var(--cor); color: var(--cor); }
</style>
