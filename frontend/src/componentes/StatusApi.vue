<script setup>
import { onMounted, ref } from 'vue'
import { verificarSaude } from '@/servicos/api'

// No plano gratuito do Render a API dorme; a primeira resposta pode demorar.
const status = ref('verificando')

onMounted(async () => {
  try {
    await verificarSaude()
    status.value = 'online'
  } catch {
    status.value = 'offline'
  }
})
</script>

<template>
  <span class="status" :class="status">API: {{ status }}</span>
</template>

<style scoped>
.status { font-size: 0.85rem; padding: 0.2rem 0.6rem; border-radius: 999px; background: #2a3441; }
.online { color: #8bd17c; }
.offline { color: #f07c7c; }
.verificando { color: #c7c7c7; }
</style>
