<script setup>
// Cartão clicável que abre um pop-up (ex.: "O que mais pesou", "Insights", "Chat").
// Enquanto a parte dele está sendo gerada, mostra "gerando..." e fica desativado.
import { useI18n } from 'vue-i18n'
import Icone from '@/componentes/Icone.vue'

const { t } = useI18n()

defineProps({
  icone: { type: String, required: true },
  titulo: { type: String, required: true },
  texto: { type: String, default: '' },
  cor: { type: String, default: 'var(--destaque)' },
  carregando: { type: Boolean, default: false },
  desativado: { type: Boolean, default: false },
})
defineEmits(['abrir'])
</script>

<template>
  <button type="button" class="atalho" :class="{ carregando }" :style="{ '--cor': cor }" :disabled="carregando || desativado" @click="$emit('abrir')">
    <span class="icone-atalho">
      <span v-if="carregando" class="giro" />
      <Icone v-else :nome="icone" :tamanho="18" />
    </span>
    <span class="textos">
      <strong>{{ titulo }}</strong>
      <small>{{ carregando ? t('comum.gerando') : texto }}</small>
    </span>
    <Icone v-if="!carregando" nome="seta-dir" :tamanho="16" class="seta" />
  </button>
</template>

<style scoped>
.atalho {
  display: flex; align-items: center; gap: 0.7rem; width: 100%; padding: 0.75rem 0.85rem; text-align: left; cursor: pointer;
  color: var(--texto); background: rgba(0, 0, 0, 0.25); border: 1px solid var(--borda); border-left: 3px solid var(--cor); border-radius: 4px;
  transition: transform 0.15s, background 0.15s, box-shadow 0.15s; animation: entrar 0.4s ease-out both;
}
.atalho:hover:not(:disabled) { transform: translateY(-2px); background: color-mix(in srgb, var(--cor) 10%, rgba(0, 0, 0, 0.25)); box-shadow: 0 6px 18px rgba(0, 0, 0, 0.4), 0 0 0 1px var(--cor); }
.atalho:disabled { cursor: default; }
.atalho:disabled:not(.carregando) { opacity: 0.45; }
.icone-atalho {
  display: grid; place-items: center; width: 34px; height: 34px; flex-shrink: 0; border-radius: 6px;
  color: var(--cor); background: color-mix(in srgb, var(--cor) 14%, transparent);
}
.textos { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; flex: 1; }
strong { color: #fff; font-weight: 600; font-size: 0.88rem; }
small { color: var(--texto-fraco); font-size: 0.74rem; line-height: 1.3; }
.carregando small { color: var(--cor); }
.seta { color: var(--texto-fraco); transition: transform 0.15s, color 0.15s; }
.atalho:hover:not(:disabled) .seta { color: var(--cor); transform: translateX(3px); }
.giro { width: 14px; height: 14px; border: 2px solid var(--cor); border-right-color: transparent; border-radius: 50%; animation: girar 0.7s linear infinite; }
</style>
