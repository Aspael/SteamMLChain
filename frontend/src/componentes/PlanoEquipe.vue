<script setup>
// O plano do Atlas: o que ele entendeu e o que cada especialista faz (com a função de cada um).
import { AGENTES } from '@/servicos/orquestrador'

const props = defineProps({
  plano: { type: Object, default: null },
  visitados: { type: Array, default: () => [] },
  ativo: { type: String, default: null },
  rodando: { type: Boolean, default: false },
})

function status(agente) {
  if (props.ativo === agente && props.rodando) return 'trabalhando'
  if (props.visitados.includes(agente)) return props.rodando ? 'entregou' : 'concluído'
  return 'na fila'
}
</script>

<template>
  <div v-if="plano" class="plano">
    <div class="topo">
      <b :style="{ color: AGENTES.agente_supervisor.cor }">Atlas</b> montou o plano
      <span v-if="plano.entendimento" class="entendeu">“{{ plano.entendimento }}”</span>
    </div>
    <ol v-if="plano.tarefas.length" class="tarefas">
      <li v-for="t in plano.tarefas" :key="t.agente" :style="{ '--cor': AGENTES[t.agente]?.cor }">
        <div class="linha">
          <b>{{ AGENTES[t.agente]?.nome }}</b>
          <span class="papel">{{ AGENTES[t.agente]?.papel }}</span>
          <span :class="['status', status(t.agente).replace(' ', '-')]">{{ status(t.agente) }}</span>
        </div>
        <div class="funcao">{{ t.funcao || AGENTES[t.agente]?.funcao }}</div>
        <div class="tarefa"><span>Tarefa:</span> {{ t.tarefa }}</div>
      </li>
      <li v-if="plano.analise_cruzada" class="cruzada" :style="{ '--cor': AGENTES.agente_recomendacao.cor }">
        <div class="linha"><b>Nexus</b><span class="papel">Análise de métricas</span></div>
        <div class="funcao">Depois do Scout, confere os números, compara com o mercado e tira as conclusões.</div>
      </li>
    </ol>
    <p v-else class="direto">Pergunta fora do tema dos jogos: o Atlas responde direto, sem acionar a equipe.</p>
  </div>
</template>

<style scoped>
.plano { font-size: 0.78rem; display: flex; flex-direction: column; gap: 0.45rem; }
.topo { color: var(--texto-fraco); }
.entendeu { display: block; color: var(--texto); font-style: italic; margin-top: 0.15rem; }
.tarefas { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.35rem; }
.tarefas li { border-left: 3px solid var(--cor); background: rgba(0, 0, 0, 0.2); padding: 0.4rem 0.55rem; border-radius: 2px; animation: surge 0.25s ease-out; }
.linha { display: flex; align-items: center; gap: 0.4rem; }
.linha b { color: var(--cor); }
.papel { color: var(--texto-fraco); font-size: 0.7rem; }
.status { margin-left: auto; font-size: 0.62rem; text-transform: uppercase; letter-spacing: 0.05em; padding: 0.05rem 0.35rem; border-radius: 2px; background: rgba(255, 255, 255, 0.06); color: var(--texto-fraco); }
.status.trabalhando { background: rgba(102, 192, 244, 0.18); color: var(--destaque); animation: pulsa 1.2s infinite; }
.status.entregou, .status.concluído { background: rgba(164, 208, 7, 0.14); color: var(--verde); }
.funcao { color: var(--texto); margin-top: 0.15rem; line-height: 1.35; }
.tarefa { color: var(--texto-fraco); margin-top: 0.15rem; line-height: 1.35; font-size: 0.72rem; }
.tarefa span { color: var(--texto); }
.cruzada { border-left-style: dashed !important; }
.direto { margin: 0; color: var(--texto-fraco); }
@keyframes surge { from { opacity: 0; transform: translateY(4px); } }
@keyframes pulsa { 50% { opacity: 0.55; } }
</style>
