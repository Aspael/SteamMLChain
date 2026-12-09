<script setup>
import Icone from '@/componentes/Icone.vue'
import { iconeGenero } from '@/servicos/catalogo'

defineProps({ genero: { type: String, required: true } })
</script>

<template>
  <span class="tag genero" :title="genero"><Icone :nome="iconeGenero(genero)" :tamanho="12" /> {{ genero }}</span>
</template>

<style scoped>
.genero { display: inline-flex; align-items: center; gap: 0.3rem; }
</style>
