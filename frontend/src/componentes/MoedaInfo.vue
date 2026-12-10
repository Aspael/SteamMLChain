<script setup>
// Ícone "i" no topo, ao lado da API: explica por que os preços estão em dólar
// e como a Steam define o preço nas outras moedas (como o real).
import InfoBotao from '@/componentes/InfoBotao.vue'
</script>

<template>
  <InfoBotao titulo="Por que os preços estão em dólar (US$)?" class="moeda-info">
    <p>
      Na Steam, todo jogo pago precisa ter um <b>preço base obrigatório em dólar (US$)</b>. O dólar é a
      <b>moeda âncora global</b> da loja: é dele que saem os preços das outras moedas. Por isso o dataset
      registra os preços em dólar.
    </p>
    <p><b>Como fica o preço em real (R$) e nas outras moedas:</b></p>
    <ul>
      <li>O desenvolvedor define o preço base em <b>US$</b>.</li>
      <li>
        A Steam gera <b>automaticamente uma sugestão</b> de preço para cada moeda (real, euro etc.). A sugestão
        leva em conta o poder de compra de cada país, então não é só a conversão pelo câmbio.
      </li>
      <li>
        O desenvolvedor pode <b>aceitar a sugestão ou trocar o valor manualmente</b> em cada moeda. Por
        exemplo: um jogo de US$ 19,99 pode receber uma sugestão em real e o dev decidir por outro preço.
      </li>
    </ul>
    <p>
      Ou seja, o valor em dólar daqui é a referência obrigatória. O preço final em cada moeda é
      <b>decisão do desenvolvedor</b>.
    </p>
  </InfoBotao>
</template>

<style scoped>
.moeda-info :deep(.balao) { left: auto; right: 0; transform: none; width: min(400px, 90vw); }
</style>
