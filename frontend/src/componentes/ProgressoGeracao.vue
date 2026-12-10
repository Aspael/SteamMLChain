<script setup>
// Lista das etapas de uma geração com o status de cada uma (feita, rodando, pendente),
// barra de progresso e cronômetro. O estado vem de servicos/progresso.js.
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  // [{ id, texto, dica? }]
  etapas: { type: Array, required: true },
  progresso: { type: Object, required: true }, // criarProgresso().estado
})

const agora = ref(performance.now())
let relogio = null
watch(() => props.progresso.ativo, (ativo) => {
  clearInterval(relogio)
  if (ativo) relogio = setInterval(() => { agora.value = performance.now() }, 100)
}, { immediate: true })
onBeforeUnmount(() => clearInterval(relogio))

const segundos = computed(() => ((props.progresso.ativo ? agora.value - props.progresso.inicio : props.progresso.duracao) / 1000).toFixed(1))
const status = (e) => (props.progresso.feitas.includes(e.id) ? 'feita' : props.progresso.atual === e.id ? 'rodando' : 'pendente')
const porcento = computed(() => {
  const feitas = props.progresso.feitas.length + (props.progresso.atual ? 0.5 : 0)
  return Math.min(100, Math.round((feitas / props.etapas.length) * 100))
})
const atual = computed(() => props.etapas.find((e) => e.id === props.progresso.atual))
</script>

<template>
  <div class="progresso" :class="{ ativo: progresso.ativo, erro: progresso.erro }">
    <div class="topo">
      <span v-if="progresso.ativo" class="spinner" />
      <span v-else-if="progresso.erro" class="marca-erro">!</span>
      <span v-else class="marca-ok">✓</span>
      <strong>
        {{ progresso.ativo ? (atual?.texto ?? t('ferramenta.processando')) + '...' : progresso.erro ? t('ferramenta.falhou') : t('ferramenta.pronto') }}
      </strong>
      <span class="tempo">{{ segundos }}s</span>
    </div>
    <div class="barra"><i :style="{ width: porcento + '%' }" /></div>

    <ol>
      <li v-for="(e, i) in etapas" :key="e.id" :class="status(e)">
        <span class="marca">
          <span v-if="status(e) === 'rodando'" class="spinner" />
          <template v-else-if="status(e) === 'feita'">✓</template>
          <template v-else>{{ i + 1 }}</template>
        </span>
        <span class="texto">
          {{ e.texto }}
          <small v-if="e.dica && status(e) === 'rodando'">{{ e.dica }}</small>
        </span>
      </li>
    </ol>
    <p v-if="progresso.erro" class="msg-erro">{{ progresso.erro }}</p>
  </div>
</template>

<style scoped>
.progresso { padding: 0.9rem 1rem; background: rgba(0, 0, 0, 0.3); border: 1px solid var(--borda); border-radius: 4px; }
.progresso.ativo { border-color: rgba(102, 192, 244, 0.5); box-shadow: 0 0 18px rgba(102, 192, 244, 0.12); }
.topo { display: flex; align-items: center; gap: 0.55rem; }
.topo strong { color: #fff; font-weight: 600; font-size: 0.92rem; flex: 1; }
.tempo { font-family: Consolas, monospace; font-size: 0.78rem; color: var(--texto-fraco); }
.marca-ok, .marca-erro { display: grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; font-size: 0.72rem; font-weight: 700; color: #0e141b; background: var(--verde); }
.marca-erro { background: var(--vermelho); }

.barra { height: 6px; margin: 0.7rem 0 0.8rem; background: #0e141b; border-radius: 3px; overflow: hidden; }
.barra i { position: relative; display: block; height: 100%; background: linear-gradient(90deg, var(--destaque-escuro), var(--destaque)); transition: width 0.5s ease-out; overflow: hidden; }
.ativo .barra i::after { content: ''; position: absolute; inset: 0; background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.45), transparent); animation: brilho 1.1s linear infinite; }
.erro .barra i { background: var(--vermelho); }

ol { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.45rem; }
li { display: flex; align-items: flex-start; gap: 0.6rem; font-size: 0.84rem; transition: opacity 0.3s; }
.marca { display: grid; place-items: center; flex-shrink: 0; width: 20px; height: 20px; border-radius: 50%; font-size: 0.68rem; font-weight: 700; border: 1.5px solid #3d4f63; color: #5b6875; }
.feita .marca { border-color: var(--verde); background: var(--verde); color: #0e141b; }
.rodando .marca { border-color: var(--destaque); }
.texto { display: flex; flex-direction: column; gap: 0.1rem; padding-top: 1px; }
.feita .texto { color: var(--texto); }
.rodando .texto { color: #fff; font-weight: 600; }
.pendente { opacity: 0.45; }
small { font-weight: 400; font-size: 0.74rem; color: var(--texto-fraco); }
.msg-erro { margin: 0.7rem 0 0; font-size: 0.8rem; color: var(--vermelho); }

.spinner { display: inline-block; width: 12px; height: 12px; border: 2px solid var(--destaque); border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }
@keyframes gira { to { transform: rotate(360deg); } }
@keyframes brilho { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
</style>
