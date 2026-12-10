<script setup>
// Botão "i" que abre um balão explicativo. O conteúdo vai no slot.
import { onBeforeUnmount, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import Icone from '@/componentes/Icone.vue'

const { t } = useI18n()

defineProps({
  titulo: { type: String, default: '' }, // vazio = 'Como funciona' no idioma atual
  lado: { type: String, default: 'baixo' }, // 'baixo' | 'cima'
  simbolo: { type: String, default: '' }, // ex.: '$' no lugar do ícone 'i'
})

const aberto = ref(false)
const raiz = ref(null)

function fecharFora(evento) {
  if (raiz.value && !raiz.value.contains(evento.target)) aberto.value = false
}
document.addEventListener('click', fecharFora)
onBeforeUnmount(() => document.removeEventListener('click', fecharFora))
</script>

<template>
  <span ref="raiz" class="info-botao">
    <button type="button" class="gatilho" :class="{ aberto }" :title="titulo || t('comum.comoFunciona')" @click.stop="aberto = !aberto">
      <span v-if="simbolo" class="simbolo">{{ simbolo }}</span>
      <Icone v-else nome="info" :tamanho="15" />
    </button>
    <Transition name="balao">
      <div v-if="aberto" class="balao" :class="lado" role="dialog">
        <strong class="titulo-balao">{{ titulo || t('comum.comoFunciona') }}</strong>
        <div class="conteudo"><slot /></div>
      </div>
    </Transition>
  </span>
</template>

<style scoped>
.info-botao { position: relative; display: inline-flex; vertical-align: middle; }
.gatilho {
  display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; cursor: pointer;
  border: 1px solid rgba(102, 192, 244, 0.4); background: rgba(102, 192, 244, 0.1); color: var(--destaque);
}
.simbolo { font-size: 0.85rem; font-weight: 700; line-height: 1; }
.gatilho:hover, .gatilho.aberto { background: var(--destaque); color: #fff; }
.balao {
  position: absolute; left: 50%; transform: translateX(-50%); z-index: 90; width: min(360px, 90vw);
  padding: 0.8rem 0.9rem; border-radius: 4px; text-align: left; font-size: 0.82rem; line-height: 1.5;
  font-weight: 400; letter-spacing: normal; text-transform: none; color: var(--texto);
  background: #1e2a38; border: 1px solid var(--destaque); box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6);
}
.balao.baixo { top: calc(100% + 8px); }
.balao.cima { bottom: calc(100% + 8px); }
.titulo-balao { display: flex; align-items: center; gap: 0.4rem; color: #fff; margin-bottom: 0.4rem; font-size: 0.85rem; }
.conteudo :deep(p) { margin: 0 0 0.5rem; }
.conteudo :deep(ul) { margin: 0 0 0.5rem; padding-left: 1.1rem; }
.conteudo :deep(b) { color: #fff; }
.balao-enter-active, .balao-leave-active { transition: opacity 0.15s; }
.balao-enter-from, .balao-leave-to { opacity: 0; }
</style>
