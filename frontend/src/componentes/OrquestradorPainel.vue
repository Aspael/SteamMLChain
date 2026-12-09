<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { AGENTES, estado } from '@/servicos/orquestrador'
import Icone from '@/componentes/Icone.vue'

const totalAgentes = Object.keys(AGENTES).length

const lista = ref(null)

const nos = [
  { id: 'agente_supervisor', x: 150, y: 28 },
  { id: 'agente_dados', x: 50, y: 102 },
  { id: 'agente_modelo', x: 150, y: 102 },
  { id: 'agente_recomendacao', x: 250, y: 102 },
]

const statusTexto = computed(() => {
  if (estado.rodando) return 'EXECUTANDO'
  if (estado.passos.some((p) => p.status === 'erro')) return 'ERRO'
  if (estado.passos.length) return 'CONCLUÍDO'
  return 'OCIOSO'
})

const segundos = (ms) => `+${(ms / 1000).toFixed(1)}s`

const classeNo = (id) => ({
  ativo: estado.agenteAtivo === id,
  visitado: estado.visitados.includes(id),
})

const arestaAtiva = (destino) =>
  estado.visitados.includes(destino) && estado.visitados.includes('agente_supervisor')

watch(
  () => estado.passos.length,
  async () => {
    await nextTick()
    if (lista.value) lista.value.scrollTop = lista.value.scrollHeight
  },
)
</script>

<template>
  <aside class="painel" :class="{ fechado: !estado.aberto, rodando: estado.rodando }">
    <header @click="estado.aberto = !estado.aberto">
      <span class="led" :class="statusTexto.toLowerCase()" />
      <Icone nome="atividade" :tamanho="15" class="icone-topo" />
      <strong>ORQUESTRADOR</strong>
      <span v-if="estado.modo === 'demo'" class="selo-demo">DEMO</span>
      <span v-else-if="estado.modo === 'api'" class="selo-api">AO VIVO</span>
      <span class="status">{{ statusTexto }}</span>
      <button class="minimizar" :title="estado.aberto ? 'Minimizar' : 'Abrir'">
        <Icone :nome="estado.aberto ? 'seta-baixo' : 'seta-cima'" :tamanho="16" />
      </button>
    </header>

    <div v-show="estado.aberto" class="corpo">
      <!-- Grafo dos agentes -->
      <svg class="grafo" viewBox="0 0 300 130">
        <defs>
          <filter id="brilho"><feGaussianBlur stdDeviation="3" /></filter>
        </defs>
        <line
          v-for="n in nos.slice(1)" :key="'l' + n.id"
          :x1="nos[0].x" :y1="nos[0].y + 14" :x2="n.x" :y2="n.y - 14"
          class="aresta" :class="{ ligada: arestaAtiva(n.id), fluxo: estado.agenteAtivo === n.id }"
          :style="{ stroke: arestaAtiva(n.id) ? AGENTES[n.id].cor : undefined }"
        />
        <g v-for="n in nos" :key="n.id" class="no" :class="classeNo(n.id)">
          <rect
            v-if="estado.agenteAtivo === n.id"
            :x="n.x - 46" :y="n.y - 16" width="92" height="32" rx="4"
            :fill="AGENTES[n.id].cor" filter="url(#brilho)" class="aura"
          />
          <rect
            :x="n.x - 44" :y="n.y - 14" width="88" height="28" rx="3"
            class="caixa" :style="{ stroke: classeNo(n.id).visitado ? AGENTES[n.id].cor : undefined }"
          />
          <Icone
            :nome="AGENTES[n.id].icone" :tamanho="13" :x="n.x - 37" :y="n.y - 6.5"
            :style="{ color: classeNo(n.id).visitado ? AGENTES[n.id].cor : '#5b6875' }"
          />
          <text :x="n.x + 8" :y="n.y + 4" text-anchor="middle"
                :fill="classeNo(n.id).visitado ? AGENTES[n.id].cor : '#5b6875'">
            {{ AGENTES[n.id].nome }}
          </text>
        </g>
      </svg>

      <p v-if="estado.pergunta" class="pergunta" :title="estado.pergunta"><Icone nome="seta-dir" :tamanho="12" /> {{ estado.pergunta }}</p>

      <!-- Linha do tempo dos passos -->
      <ol ref="lista" class="passos">
        <li v-if="!estado.passos.length" class="vazio">
          Nenhuma execução ainda. Fale com os agentes no chat ou busque um jogo para ver cada passo aqui.
        </li>
        <li v-for="p in estado.passos" :key="p.id" :class="['passo', p.status]">
          <span
            class="sigla" :title="AGENTES[p.agente]?.nome ?? 'Sistema'"
            :style="{ color: AGENTES[p.agente]?.cor, borderColor: AGENTES[p.agente]?.cor }"
          ><Icone :nome="AGENTES[p.agente]?.icone ?? 'monitor'" :tamanho="12" /></span>
          <div class="texto">
            <div class="linha">
              <span class="titulo">{{ p.titulo }}</span>
              <span class="tempo">{{ segundos(p.tempo) }}</span>
            </div>
            <div v-if="p.detalhe" class="detalhe">{{ p.detalhe }}</div>
          </div>
          <span class="marca-passo">
            <span v-if="p.status === 'rodando'" class="spinner" />
            <Icone v-else-if="p.status === 'erro'" nome="x" :tamanho="14" :traco="3" />
            <Icone v-else nome="check" :tamanho="14" :traco="3" />
          </span>
        </li>
      </ol>

      <footer>
        <span>{{ estado.passos.length }} passos</span>
        <span>{{ estado.visitados.length }}/{{ totalAgentes }} agentes</span>
        <span v-if="!estado.rodando && estado.duracao">{{ (estado.duracao / 1000).toFixed(1) }}s total</span>
      </footer>
    </div>
  </aside>
</template>

<style scoped>
.painel {
  position: fixed;
  left: 1rem;
  bottom: 1rem;
  width: 340px;
  z-index: 50;
  background: linear-gradient(180deg, #1e2a38 0%, #121a23 100%);
  border: 1px solid #000;
  border-radius: 4px;
  box-shadow: 0 0 0 1px #2f4256, 0 10px 30px rgba(0, 0, 0, 0.7);
  font-size: 0.8rem;
  overflow: hidden;
}
.painel.rodando { box-shadow: 0 0 0 1px var(--destaque), 0 0 18px rgba(102, 192, 244, 0.35), 0 10px 30px rgba(0, 0, 0, 0.7); }

header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.7rem;
  background: linear-gradient(90deg, #2a475e, #1b2838);
  cursor: pointer;
  user-select: none;
}
.icone-topo { color: var(--destaque); }
header strong { color: #fff; letter-spacing: 0.12em; font-size: 0.75rem; }
.status { margin-left: auto; color: var(--texto-fraco); font-size: 0.68rem; letter-spacing: 0.08em; }
.minimizar { display: flex; background: none; border: none; color: var(--texto); cursor: pointer; padding: 0 0.2rem; }
.selo-api { font-size: 0.65rem; font-weight: 700; padding: 0.1rem 0.4rem; border-radius: 2px; background: var(--verde); color: #1b1b1b; }

.led { width: 8px; height: 8px; border-radius: 50%; background: #5b6875; }
.led.executando { background: var(--destaque); box-shadow: 0 0 8px var(--destaque); animation: pisca 0.8s infinite alternate; }
.led.concluído { background: var(--verde); box-shadow: 0 0 6px var(--verde); }
.led.erro { background: var(--vermelho); }

.grafo { display: block; width: 100%; height: 130px; background: radial-gradient(circle at 50% 40%, rgba(102,192,244,0.08), transparent 70%); }
.aresta { stroke: #2f3e4e; stroke-width: 2; transition: stroke 0.3s; }
.aresta.fluxo { stroke-dasharray: 6 4; animation: fluxo 0.6s linear infinite; }
.caixa { fill: #0e141b; stroke: #2f3e4e; stroke-width: 1.5; transition: stroke 0.3s; }
.no text { font-size: 11px; font-weight: 600; letter-spacing: 0.04em; transition: fill 0.3s; }
.aura { opacity: 0.55; animation: pulso 1s ease-in-out infinite alternate; }

.pergunta {
  margin: 0;
  padding: 0.3rem 0.7rem;
  color: var(--destaque);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  border-top: 1px solid #0b1016;
  border-bottom: 1px solid #0b1016;
  background: rgba(0, 0, 0, 0.25);
}

.passos { list-style: none; margin: 0; padding: 0.4rem; max-height: 220px; overflow-y: auto; }
.vazio { color: var(--texto-fraco); padding: 0.8rem 0.4rem; text-align: center; line-height: 1.4; }
.passo {
  display: flex;
  gap: 0.5rem;
  align-items: flex-start;
  padding: 0.4rem;
  border-radius: 3px;
  animation: entra 0.25s ease-out;
}
.passo:hover { background: rgba(102, 192, 244, 0.06); }
.passo.rodando { background: rgba(102, 192, 244, 0.08); }
.sigla { display: grid; place-items: center; width: 22px; height: 22px; border: 1px solid; border-radius: 3px; color: var(--texto-fraco); background: rgba(0, 0, 0, 0.3); }
.texto { flex: 1; min-width: 0; }
.linha { display: flex; justify-content: space-between; gap: 0.5rem; }
.titulo { color: #e5eef5; }
.tempo { color: #5b6875; font-family: Consolas, monospace; font-size: 0.7rem; }
.detalhe { color: var(--texto-fraco); font-size: 0.72rem; margin-top: 0.1rem; overflow-wrap: anywhere; }
.marca-passo { width: 14px; display: flex; justify-content: center; color: var(--verde); margin-top: 3px; }
.erro .marca-passo, .erro .titulo { color: var(--vermelho); }
.spinner { display: inline-block; width: 10px; height: 10px; border: 2px solid var(--destaque); border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }

footer { display: flex; gap: 1rem; padding: 0.4rem 0.7rem; border-top: 1px solid #0b1016; color: #5b6875; font-size: 0.7rem; }

@keyframes pisca { to { opacity: 0.35; } }
@keyframes pulso { to { opacity: 0.15; } }
@keyframes gira { to { transform: rotate(360deg); } }
@keyframes fluxo { to { stroke-dashoffset: -10; } }
@keyframes entra { from { opacity: 0; transform: translateX(8px); } }

@media (max-width: 600px) {
  .painel { left: 0.5rem; right: 0.5rem; bottom: 3.8rem; width: auto; }
}
</style>
