<script setup>
// Cartões com as métricas que os agentes calcularam (Scout, Nexus, Oráculo), agrupadas por consulta.
import { AGENTES } from '@/servicos/orquestrador'
import { t } from '@/i18n'

defineProps({
  grupos: { type: Array, default: () => [] }, // [{ id, agente, titulo, itens: [{ rotulo, valor, tom }] }]
  compacto: { type: Boolean, default: false },
})
</script>

<template>
  <div :class="['metricas', { compacto }]">
    <div v-for="(g, gi) in grupos" :key="g.id ?? gi" class="grupo entra" :style="{ '--i': gi, '--cor': AGENTES[g.agente]?.cor }">
      <div class="cabeca">
        <b>{{ AGENTES[g.agente]?.nome ?? t('orquestrador.metricas.agente') }}</b>
        <span>{{ g.titulo }}</span>
      </div>
      <div class="itens">
        <div v-for="it in g.itens" :key="it.rotulo" :class="['item', it.tom]">
          <span class="valor">{{ it.valor }}</span>
          <span class="rotulo">{{ it.rotulo }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.metricas { display: flex; flex-direction: column; gap: 0.55rem; }
.grupo { border: 1px solid rgba(255, 255, 255, 0.07); border-left: 3px solid var(--cor, var(--destaque)); background: rgba(0, 0, 0, 0.22); border-radius: 3px; padding: 0.55rem 0.65rem; }
.cabeca { display: flex; gap: 0.4rem; align-items: baseline; font-size: 0.72rem; margin-bottom: 0.45rem; color: var(--texto-fraco); }
.cabeca b { color: var(--cor, var(--destaque)); text-transform: uppercase; letter-spacing: 0.06em; font-size: 0.66rem; }
.itens { display: grid; grid-template-columns: repeat(auto-fill, minmax(118px, 1fr)); gap: 0.4rem; }
.item { background: rgba(255, 255, 255, 0.035); border-radius: 3px; padding: 0.4rem 0.5rem; display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; }
.valor { font-size: 1rem; font-weight: 600; color: #fff; overflow-wrap: anywhere; line-height: 1.2; }
.rotulo { font-size: 0.66rem; color: var(--texto-fraco); line-height: 1.25; }
.item.bom .valor { color: var(--verde); }
.item.ruim .valor { color: var(--vermelho); }
.compacto .itens { grid-template-columns: repeat(auto-fill, minmax(100px, 1fr)); }
.compacto .valor { font-size: 0.88rem; }
</style>
