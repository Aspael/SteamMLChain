<script setup>
import { onMounted } from 'vue'
import Icone from '@/componentes/Icone.vue'
import { carregarCotacao, definirMoeda, formatarCotacao, moeda } from '@/servicos/moeda'

onMounted(carregarCotacao)

const dica = () =>
  moeda.cotacao
    ? `${formatarCotacao()} · ${moeda.cotacao.fonte}`
    : moeda.carregando ? 'Buscando cotação...' : 'Cotação indisponível: preços em dólar'
</script>

<template>
  <div class="moeda" :title="dica()">
    <button :class="{ ativo: moeda.atual === 'USD' || !moeda.cotacao }" @click="definirMoeda('USD')">
      <Icone nome="dolar" :tamanho="14" /> US$
    </button>
    <button :class="{ ativo: moeda.atual === 'BRL' && moeda.cotacao }" :disabled="!moeda.cotacao" @click="definirMoeda('BRL')">
      <Icone nome="cedula" :tamanho="14" /> R$
    </button>
    <span v-if="moeda.cotacao" class="cotacao"><Icone nome="trocar" :tamanho="12" /> {{ formatarCotacao() }}</span>
  </div>
</template>

<style scoped>
.moeda { display: flex; align-items: center; gap: 2px; background: rgba(0, 0, 0, 0.3); border-radius: 3px; padding: 2px; }
button {
  display: flex; align-items: center; gap: 0.3rem; border: none; border-radius: 2px; cursor: pointer;
  padding: 0.3rem 0.55rem; font-size: 0.75rem; font-weight: 600; background: none; color: var(--texto-fraco);
}
button:hover:not(:disabled) { color: #fff; }
button.ativo { background: var(--destaque); color: #fff; }
button:disabled { opacity: 0.4; cursor: not-allowed; }
.cotacao { display: flex; align-items: center; gap: 0.3rem; padding: 0 0.5rem; font-size: 0.7rem; color: var(--texto-fraco); white-space: nowrap; }
@media (max-width: 900px) { .cotacao { display: none; } }
</style>
