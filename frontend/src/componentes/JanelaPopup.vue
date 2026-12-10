<script setup>
// Pop-up (janela modal) no visual do site. Abre por v-model, fecha no X, no Esc ou clicando fora.
// O conteúdo fica montado quando fecha (v-show): um chat dentro dele não perde a conversa.
//   <JanelaPopup v-model="aberto" titulo="Orquestrador" icone="rede" cor="#66c0f4" tamanho="g">
//     ...conteúdo...
//     <template #rodape>...botões...</template>
//   </JanelaPopup>
import { onBeforeUnmount, watch } from 'vue'
import Icone from '@/componentes/Icone.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  titulo: { type: String, required: true },
  subtitulo: { type: String, default: '' },
  icone: { type: String, default: '' },
  cor: { type: String, default: 'var(--destaque)' },
  tamanho: { type: String, default: 'm' }, // 'p' | 'm' | 'g'
})
const emit = defineEmits(['update:modelValue'])

const fechar = () => emit('update:modelValue', false)
const teclou = (e) => { if (e.key === 'Escape') fechar() }

// Trava a rolagem da página enquanto houver pop-up aberto (conta quantos estão abertos).
function travar(aberto) {
  const n = Number(document.body.dataset.popups || 0) + (aberto ? 1 : -1)
  document.body.dataset.popups = String(Math.max(0, n))
  document.body.style.overflow = n > 0 ? 'hidden' : ''
  aberto ? document.addEventListener('keydown', teclou) : document.removeEventListener('keydown', teclou)
}
watch(() => props.modelValue, (aberto, antes) => { if (aberto !== !!antes) travar(aberto) }, { immediate: true })
onBeforeUnmount(() => { if (props.modelValue) travar(false) })
</script>

<template>
  <Teleport to="body">
    <Transition name="popup">
      <div v-show="modelValue" class="fundo-popup" @mousedown.self="fechar">
        <section class="janela" :class="tamanho" :style="{ '--cor': cor }" role="dialog" aria-modal="true" :aria-label="titulo">
          <header>
            <span v-if="icone" class="icone-titulo"><Icone :nome="icone" :tamanho="18" /></span>
            <div class="textos">
              <h2>{{ titulo }} <slot name="info" /></h2>
              <small v-if="subtitulo">{{ subtitulo }}</small>
            </div>
            <button type="button" class="fechar" title="Fechar (Esc)" @click="fechar"><Icone nome="x" :tamanho="18" /></button>
          </header>
          <div class="corpo"><slot /></div>
          <footer v-if="$slots.rodape"><slot name="rodape" /></footer>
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
.janela.p { max-width: 460px; }
.janela.m { max-width: 640px; }
.janela.g { max-width: 920px; }
header {
  display: flex; align-items: center; gap: 0.7rem; padding: 0.9rem 1.1rem;
  border-bottom: 1px solid var(--borda); background: rgba(0, 0, 0, 0.18);
}
.icone-titulo {
  display: grid; place-items: center; width: 34px; height: 34px; flex-shrink: 0; border-radius: 6px;
  color: var(--cor); background: color-mix(in srgb, var(--cor) 14%, transparent); border: 1px solid color-mix(in srgb, var(--cor) 35%, transparent);
}
.textos { display: flex; flex-direction: column; min-width: 0; flex: 1; }
h2 { display: flex; align-items: center; gap: 0.45rem; font-size: 1.1rem; }
.textos small { color: var(--texto-fraco); font-size: 0.78rem; line-height: 1.35; }
.fechar {
  display: grid; place-items: center; width: 32px; height: 32px; flex-shrink: 0; border-radius: 4px; cursor: pointer;
  background: none; border: 1px solid transparent; color: var(--texto-fraco); transition: all 0.15s;
}
.fechar:hover { color: #fff; background: rgba(240, 124, 124, 0.15); border-color: rgba(240, 124, 124, 0.4); }
.corpo { padding: 1.1rem; overflow-y: auto; }
footer {
  display: flex; justify-content: flex-end; align-items: center; gap: 0.6rem; flex-wrap: wrap;
  padding: 0.8rem 1.1rem; border-top: 1px solid var(--borda); background: rgba(0, 0, 0, 0.18);
}

.popup-enter-active, .popup-leave-active { transition: opacity 0.2s; }
.popup-enter-active .janela, .popup-leave-active .janela { transition: transform 0.22s cubic-bezier(0.2, 0.9, 0.3, 1.2), opacity 0.2s; }
.popup-enter-from, .popup-leave-to { opacity: 0; }
.popup-enter-from .janela, .popup-leave-to .janela { transform: translateY(14px) scale(0.97); opacity: 0; }

@media (max-width: 640px) {
  .fundo-popup { padding: 0; place-items: end stretch; }
  .janela { max-height: 92vh; border-radius: 10px 10px 0 0; }
}
</style>
