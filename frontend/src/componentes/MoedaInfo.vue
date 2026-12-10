<script setup>
// Ícone "i" no topo, ao lado da API: explica que os preços estão em dólar.
import InfoBotao from '@/componentes/InfoBotao.vue'
</script>

<template>
  <InfoBotao titulo="Preços em dólar (US$)" class="moeda-info">
    <p>Os preços do dataset estão em <b>dólar (US$)</b>, do jeito que a Steam registra.</p>
    <p>
      Isso é uma referência: quem lança o jogo pode definir um preço diferente para cada país. Um dev que
      lança no <b>Brasil</b>, por exemplo, pode escolher um valor em real que não seja a conversão direta do dólar.
    </p>
    <p>A <b>decisão final do preço é 100% do desenvolvedor</b>.</p>
  </InfoBotao>
</template>

<style scoped>
.moeda-info :deep(.balao) { left: auto; right: 0; transform: none; }
</style>
