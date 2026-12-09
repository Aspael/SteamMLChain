<script setup>
import { onMounted, ref } from 'vue'
import { verificarSaude } from '@/servicos/api'
import Icone from '@/componentes/Icone.vue'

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
  <span class="status" :class="status"><Icone nome="servidor" :tamanho="14" /><i />API {{ status }}</span>
</template>

<style scoped>
.status {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  padding: 0.3rem 0.7rem;
  border-radius: 2px;
  background: rgba(255, 255, 255, 0.05);
}
i { width: 8px; height: 8px; border-radius: 50%; background: currentColor; box-shadow: 0 0 6px currentColor; }
.online { color: var(--verde); }
.offline { color: var(--vermelho); }
.verificando { color: var(--texto-fraco); }
</style>
