<script setup>
// Botão "Orquestrador" com o status ao vivo (luz + passos). Clicar abre o orquestrador num pop-up.
import { computed, ref } from 'vue'
import Icone from '@/componentes/Icone.vue'
import JanelaPopup from '@/componentes/JanelaPopup.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import { estado } from '@/servicos/orquestrador'
import { t } from '@/i18n'

const aberto = ref(false)
defineExpose({ abrir: () => { aberto.value = true } })

const status = computed(() => {
  if (estado.rodando) return 'executando'
  if (estado.passos.some((p) => p.status === 'erro')) return 'erro'
  return estado.passos.length ? 'concluido' : 'ocioso'
})
</script>

<template>
  <button type="button" class="botao-pilula orquestrador" :class="status" @click="aberto = true">
    <Icone nome="rede" :tamanho="16" />
    <span class="nome">{{ t('orquestrador.botao.nome') }}</span>
    <span class="led" />
    <small>{{ t(`orquestrador.botao.status.${status}`) }}<template v-if="estado.passos.length">{{ t('orquestrador.botao.passos', { n: estado.passos.length }) }}</template></small>
  </button>

  <JanelaPopup
    v-model="aberto" :titulo="t('orquestrador.botao.nome')" tamanho="m"
    :subtitulo="t('orquestrador.botao.subtitulo')"
  >
    <OrquestradorPainel class="painel-popup" />
  </JanelaPopup>
</template>

<style scoped>
.orquestrador .led { width: 8px; height: 8px; border-radius: 50%; background: #5b6875; }
.orquestrador.executando { border-color: var(--destaque); box-shadow: 0 0 14px rgba(102, 192, 244, 0.35); }
.orquestrador.executando .led { background: var(--destaque); box-shadow: 0 0 8px var(--destaque); animation: pisca 0.8s infinite alternate; }
.orquestrador.concluido .led { background: var(--verde); box-shadow: 0 0 6px var(--verde); }
.orquestrador.erro .led { background: var(--vermelho); }
.painel-popup { box-shadow: none; }
@keyframes pisca { to { opacity: 0.35; } }
@media (max-width: 520px) { .orquestrador small { display: none; } }
</style>
