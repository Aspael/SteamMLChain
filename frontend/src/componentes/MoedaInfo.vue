<script setup>
// Ícone "i" que explica por que os preços estão em dólar
// e como a Steam define o preço nas outras moedas (como o real).
// Os textos são nossos (i18n/*/moeda.js), por isso podem ir com v-html.
import { useI18n } from 'vue-i18n'
import InfoBotao from '@/componentes/InfoBotao.vue'

const { t } = useI18n()
</script>

<template>
  <InfoBotao :titulo="t('moeda.titulo')" lado="cima" class="moeda-info">
    <p v-html="t('moeda.p1')" />
    <p><b>{{ t('moeda.comoFica') }}</b></p>
    <ul>
      <li v-html="t('moeda.passo1')" />
      <li v-html="t('moeda.passo2')" />
      <li v-html="t('moeda.passo3')" />
    </ul>
    <p v-html="t('moeda.p2')" />
  </InfoBotao>
</template>

<style scoped>
/* Abre para cima e alinhado à direita: no fim do pop-up de Configurações não é cortado. */
.moeda-info :deep(.balao) { width: min(380px, 80vw); left: auto; right: -8px; transform: none; }
</style>
