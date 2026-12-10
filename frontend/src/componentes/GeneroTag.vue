<script setup>
// Tag de gênero: a chave continua em português (igual à API); o nome exibido segue o idioma do site.
import { nomeGenero } from '@/i18n'

defineProps({ genero: { type: String, required: true } })
</script>

<template>
  <span class="tag genero" :title="nomeGenero(genero)">{{ nomeGenero(genero) }}</span>
</template>

<style scoped>
.genero { display: inline-flex; align-items: center; gap: 0.3rem; }
</style>
