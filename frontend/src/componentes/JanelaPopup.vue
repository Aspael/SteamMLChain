<script>
// Janelas abertas, da mais antiga para a mais nova: o Esc fecha só a que está por cima.
const pilha = []
</script>

<script setup>
// Pop-up (janela modal) no visual do site. Abre por v-model, fecha no X, no Esc ou clicando fora.
// O conteúdo fica montado quando fecha (v-show): um chat dentro dele não perde a conversa.
// Com `minimizavel`, ganha o botão de minimizar ao lado do X: a janela vira uma barra no canto
// da tela, a página volta a funcionar e o conteúdo continua rodando por trás.
//   <JanelaPopup v-model="aberto" titulo="Orquestrador" cor="#66c0f4" tamanho="g" minimizavel>
//     ...conteúdo...
//     <template #rodape>...botões...</template>
//   </JanelaPopup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import Icone from '@/componentes/Icone.vue'

const { t } = useI18n()

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  titulo: { type: String, required: true },
  subtitulo: { type: String, default: '' },
  cor: { type: String, default: 'var(--destaque)' },
  tamanho: { type: String, default: 'm' }, // 'pp' | 'p' | 'm' | 'g'
  minimizavel: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue'])

const minimizado = ref(false)
defineExpose({ restaurar: () => { minimizado.value = false } })
const fechar = () => { minimizado.value = false; emit('update:modelValue', false) }
const alternarMinimizado = () => { minimizado.value = !minimizado.value }
const teclou = (e) => { if (e.key === 'Escape' && pilha.at(-1) === teclou) setTimeout(fechar) }

// Reabrir pelo botão da página traz a janela de volta ao tamanho normal.
watch(() => props.modelValue, (aberto) => { if (aberto) minimizado.value = false })

// Trava a rolagem da página (e ouve o Esc) só enquanto a janela está aberta e não minimizada.
const bloqueia = computed(() => props.modelValue && !minimizado.value)
function travar(sim) {
  const n = Number(document.body.dataset.popups || 0) + (sim ? 1 : -1)
  document.body.dataset.popups = String(Math.max(0, n))
  document.body.style.overflow = n > 0 ? 'hidden' : ''
  if (sim) pilha.push(teclou)
  else if (pilha.includes(teclou)) pilha.splice(pilha.indexOf(teclou), 1)
  sim ? document.addEventListener('keydown', teclou) : document.removeEventListener('keydown', teclou)
}
watch(bloqueia, (sim, antes) => { if (sim !== !!antes) travar(sim) }, { immediate: true })
onBeforeUnmount(() => { if (bloqueia.value) travar(false) })
</script>

<template>
  <Teleport to="body">
    <Transition name="popup">
      <div v-show="modelValue" class="fundo-popup" :class="{ minimizado }" @mousedown.self="fechar">
        <section
          class="janela" :class="[tamanho, { minimizada: minimizado }]" :style="{ '--cor': cor }"
          role="dialog" :aria-modal="!minimizado" :aria-label="titulo"
        >
          <header @click="minimizado && alternarMinimizado()">
            <div class="textos">
              <h2>{{ titulo }} <slot v-if="!minimizado" name="info" /></h2>
              <small v-if="subtitulo && !minimizado">{{ subtitulo }}</small>
            </div>
            <button
              v-if="minimizavel" type="button" class="botao-janela"
              :title="minimizado ? t('comum.restaurar') : t('comum.minimizar')" @click.stop="alternarMinimizado"
            >
              <Icone :nome="minimizado ? 'restaurar' : 'minimizar'" :tamanho="18" />
            </button>
            <button type="button" class="botao-janela fechar" :title="t('comum.fecharEsc')" @click.stop="fechar"><Icone nome="x" :tamanho="18" /></button>
          </header>
          <div v-show="!minimizado" class="corpo"><slot /></div>
          <footer v-if="$slots.rodape" v-show="!minimizado"><slot name="rodape" /></footer>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.fundo-popup {
  position: fixed; inset: 0; z-index: 100; display: grid; place-items: center; padding: 1.2rem;
  background: rgba(8, 12, 18, 0.72); backdrop-filter: blur(4px);
}
.janela {
  display: flex; flex-direction: column; width: 100%; max-height: calc(100vh - 2.4rem);
  background: linear-gradient(160deg, #22364a 0%, #172331 55%, #131c27 100%);
  border: 1px solid var(--borda); border-top: 3px solid var(--cor); border-radius: 6px;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.7), 0 0 0 1px rgba(0, 0, 0, 0.4), 0 0 40px color-mix(in srgb, var(--cor) 12%, transparent);
}
.janela.pp { max-width: 380px; }
.janela.p { max-width: 460px; }
.janela.m { max-width: 640px; }
.janela.g { max-width: 920px; }
header {
  display: flex; align-items: center; gap: 0.4rem; padding: 0.9rem 1.1rem;
  border-bottom: 1px solid var(--borda); background: rgba(0, 0, 0, 0.18);
}
.textos { display: flex; flex-direction: column; min-width: 0; flex: 1; margin-right: 0.4rem; }
h2 { display: flex; align-items: center; gap: 0.45rem; font-size: 1.1rem; }
.textos small { color: var(--texto-fraco); font-size: 0.78rem; line-height: 1.35; }
.botao-janela {
  display: grid; place-items: center; width: 32px; height: 32px; flex-shrink: 0; border-radius: 4px; cursor: pointer;
  background: none; border: 1px solid transparent; color: var(--texto-fraco); transition: all 0.15s;
}
.botao-janela:hover { color: #fff; background: rgba(102, 192, 244, 0.12); border-color: rgba(102, 192, 244, 0.35); }
.botao-janela.fechar:hover { background: rgba(240, 124, 124, 0.15); border-color: rgba(240, 124, 124, 0.4); }
.corpo { padding: 1.1rem; overflow-y: auto; }
footer {
  display: flex; justify-content: flex-end; align-items: center; gap: 0.6rem; flex-wrap: wrap;
  padding: 0.8rem 1.1rem; border-top: 1px solid var(--borda); background: rgba(0, 0, 0, 0.18);
}

/* Minimizado: sem fundo escuro, a página volta a ser clicável e a janela vira uma barra no canto. */
.fundo-popup.minimizado { background: none; backdrop-filter: none; pointer-events: none; }
.janela.minimizada {
  position: fixed; right: 1.2rem; bottom: 1.2rem; width: 320px; max-width: calc(100vw - 2.4rem);
  pointer-events: auto; animation: encolhe 0.2s ease-out;
}
.janela.minimizada header { cursor: pointer; border-bottom: none; padding: 0.6rem 0.6rem 0.6rem 1rem; }
.janela.minimizada h2 { font-size: 0.95rem; }
.janela.minimizada header:hover { background: color-mix(in srgb, var(--cor) 10%, rgba(0, 0, 0, 0.18)); }
@keyframes encolhe { from { opacity: 0; transform: translateY(12px); } }

.popup-enter-active, .popup-leave-active { transition: opacity 0.2s; }
.popup-enter-active .janela, .popup-leave-active .janela { transition: transform 0.22s cubic-bezier(0.2, 0.9, 0.3, 1.2), opacity 0.2s; }
.popup-enter-from, .popup-leave-to { opacity: 0; }
.popup-enter-from .janela, .popup-leave-to .janela { transform: translateY(14px) scale(0.97); opacity: 0; }

@media (max-width: 640px) {
  .fundo-popup { padding: 0; place-items: end stretch; }
  .janela { max-height: 92vh; border-radius: 10px 10px 0 0; }
  .janela.pp { max-width: none; }
  .janela.minimizada { right: 0.6rem; bottom: 0.6rem; border-radius: 6px; }
}
</style>
