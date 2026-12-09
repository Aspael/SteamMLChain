<script setup>
// Demonstração animada da equipe de agentes: roda exemplos de perguntas em loop,
// acendendo quem está trabalhando no diagrama e escrevendo cada passo ao lado.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { AGENTES } from '@/servicos/orquestrador'

const EXEMPLOS = [
  {
    agente: 'agente_dados',
    pergunta: 'Quais RPGs são mais bem avaliados?',
    passos: [
      ['agente_supervisor', 'Entendi: é uma pergunta sobre os dados. Chamando o Scout.'],
      ['agente_dados', 'Usando buscar_jogos: gênero RPG, ordenado por avaliação.'],
      ['agente_dados', 'Usando estatisticas: média de 84% de avaliações positivas.'],
      ['agente_supervisor', 'Pronto! Aqui está o top 5 de RPGs, com nota e preço.'],
    ],
  },
  {
    agente: 'agente_modelo',
    pergunta: 'Um RPG indie de US$ 15 tende a ser bem avaliado?',
    passos: [
      ['agente_supervisor', 'Isso é uma previsão. Chamando o Oráculo.'],
      ['agente_modelo', 'Usando preparar_features: gêneros, preço e plataformas viram números.'],
      ['agente_modelo', 'Usando prever_bem_avaliado: 77% de chance.'],
      ['agente_supervisor', 'Boa chance! O que mais ajuda é a combinação RPG + Indie.'],
    ],
  },
  {
    agente: 'agente_recomendacao',
    pergunta: 'Gostei de Hades, o que mais jogar?',
    passos: [
      ['agente_supervisor', 'Você quer recomendações. Chamando o Nexus.'],
      ['agente_recomendacao', 'Usando perfil_do_jogador: ação, roguelike, indie.'],
      ['agente_recomendacao', 'Usando buscar_similares: Hollow Knight, Dead Cells, Slay the Spire.'],
      ['agente_supervisor', 'Aqui vão 3 jogos parecidos com Hades, com o motivo de cada um.'],
    ],
  },
]

const nos = [
  { id: 'agente_supervisor', x: 200, y: 50 },
  { id: 'agente_dados', x: 70, y: 175 },
  { id: 'agente_modelo', x: 200, y: 175 },
  { id: 'agente_recomendacao', x: 330, y: 175 },
]

const exemplo = ref(0)
const passo = ref(-1) // -1 = só a pergunta
let timer

const atual = computed(() => EXEMPLOS[exemplo.value])
const ativo = computed(() => (passo.value < 0 ? 'agente_supervisor' : atual.value.passos[passo.value][0]))
const visiveis = computed(() => atual.value.passos.slice(0, passo.value + 1))

function avancar() {
  if (passo.value < atual.value.passos.length - 1) {
    passo.value++
  } else {
    exemplo.value = (exemplo.value + 1) % EXEMPLOS.length
    passo.value = -1
  }
}

function escolher(id) {
  const i = EXEMPLOS.findIndex((e) => e.agente === id)
  if (i < 0) return
  exemplo.value = i
  passo.value = -1
  clearInterval(timer)
  timer = setInterval(avancar, 1700)
}

onMounted(() => { timer = setInterval(avancar, 1700) })
onBeforeUnmount(() => clearInterval(timer))

const agentes = Object.entries(AGENTES).map(([id, a]) => ({ id, ...a }))
</script>

<template>
  <div class="ao-vivo cartao">
    <div class="palco">
      <svg viewBox="0 0 400 230" class="diagrama">
        <defs>
          <filter id="brilho-agente"><feGaussianBlur stdDeviation="6" /></filter>
        </defs>
        <line
          v-for="n in nos.slice(1)" :key="'l' + n.id"
          :x1="nos[0].x" :y1="nos[0].y" :x2="n.x" :y2="n.y"
          :stroke="atual.agente === n.id ? AGENTES[n.id].cor : '#2a3f55'" stroke-width="2.5"
          :class="{ fluindo: atual.agente === n.id && passo >= 0 }"
        />
        <circle
          v-if="passo >= 0" :key="`${exemplo}-${passo}`" r="6" :fill="AGENTES[atual.agente].cor" class="pacote"
          :style="{ '--x0': nos[0].x + 'px', '--y0': nos[0].y + 'px', '--x1': nos.find((n) => n.id === atual.agente).x + 'px', '--y1': nos.find((n) => n.id === atual.agente).y + 'px' }"
        />
        <g v-for="n in nos" :key="n.id" class="no" :class="{ ligado: ativo === n.id }" @click="escolher(n.id)">
          <circle v-if="ativo === n.id" :cx="n.x" :cy="n.y" r="40" :fill="AGENTES[n.id].cor" filter="url(#brilho-agente)" class="aura" />
          <circle :cx="n.x" :cy="n.y" r="30" fill="#0e1822" :stroke="AGENTES[n.id].cor" :stroke-width="ativo === n.id ? 4 : 2" />
          <text :x="n.x" :y="n.y + 5" text-anchor="middle" :fill="ativo === n.id ? '#fff' : AGENTES[n.id].cor" class="nome">{{ AGENTES[n.id].nome }}</text>
          <text :x="n.x" :y="n.y + 46" text-anchor="middle" class="papel">{{ AGENTES[n.id].papel }}</text>
        </g>
      </svg>
    </div>

    <div class="conversa">
      <span class="rotulo"><span class="led" /> Exemplo ao vivo {{ exemplo + 1 }}/{{ EXEMPLOS.length }}</span>
      <div class="pergunta">
        <small>Você pergunta</small>
        "{{ atual.pergunta }}"
      </div>
      <TransitionGroup name="passo" tag="ol" class="passos">
        <li v-for="(p, i) in visiveis" :key="`${exemplo}-${i}`" :style="{ '--cor': AGENTES[p[0]].cor }">
          <b>{{ AGENTES[p[0]].nome }}</b>
          <span>{{ p[1] }}</span>
        </li>
      </TransitionGroup>
    </div>

    <div class="equipe">
      <button
        v-for="a in agentes" :key="a.id" type="button" class="membro" :class="{ ligado: ativo === a.id }"
        :style="{ '--cor': a.cor }" @click="escolher(a.id)"
      >
        <strong>{{ a.nome }}</strong>
        <small>{{ a.papel }}</small>
        <span>{{ a.funcao }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.ao-vivo { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.2rem 2rem; padding: 1.5rem; }
.diagrama { width: 100%; display: block; overflow: visible; }
.no { cursor: pointer; }
.nome { font: 700 13px var(--fonte); transition: fill 0.3s; }
.papel { font: 600 8.5px var(--fonte); fill: #8f98a0; letter-spacing: 0.06em; text-transform: uppercase; }
.aura { opacity: 0.45; animation: respira 1.4s ease-in-out infinite alternate; }
@keyframes respira { to { opacity: 0.15; } }
.fluindo { stroke-dasharray: 7 6; animation: flui 0.6s linear infinite; }
@keyframes flui { to { stroke-dashoffset: -13; } }
.pacote { animation: viaja 1.1s ease-in-out forwards; }
@keyframes viaja {
  from { transform: translate(var(--x0), var(--y0)); }
  to { transform: translate(var(--x1), var(--y1)); opacity: 0; }
}

.conversa { display: flex; flex-direction: column; gap: 0.7rem; min-height: 260px; }
.rotulo { display: inline-flex; align-items: center; gap: 0.45rem; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.14em; color: var(--texto-fraco); }
.led { width: 8px; height: 8px; border-radius: 50%; background: var(--vermelho); box-shadow: 0 0 8px var(--vermelho); animation: pisca 1s infinite alternate; }
@keyframes pisca { to { opacity: 0.3; } }
.pergunta { padding: 0.7rem 0.9rem; background: #2c5274; border-radius: 6px; color: #fff; font-size: 0.95rem; }
.pergunta small { display: block; font-size: 0.68rem; color: #a9cbe6; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.15rem; }
.passos { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.45rem; }
.passos li { display: flex; flex-direction: column; gap: 0.1rem; padding: 0.5rem 0.75rem; background: rgba(0, 0, 0, 0.3); border-left: 3px solid var(--cor); border-radius: 3px; font-size: 0.84rem; line-height: 1.4; }
.passos b { color: var(--cor); font-size: 0.75rem; }
.passo-enter-active { transition: all 0.4s ease-out; }
.passo-enter-from { opacity: 0; transform: translateX(14px); }
.passo-leave-active { display: none; }

.equipe { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.8rem; }
.membro {
  display: flex; flex-direction: column; gap: 0.15rem; text-align: left; padding: 0.8rem 0.9rem; border-radius: 4px; cursor: pointer;
  background: rgba(0, 0, 0, 0.25); border: 1px solid #2a3f55; border-top: 3px solid var(--cor); color: var(--texto);
  transition: transform 0.25s, box-shadow 0.25s, background 0.25s;
}
.membro strong { color: var(--cor); font-size: 0.95rem; }
.membro small { color: var(--texto-fraco); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; }
.membro span { font-size: 0.78rem; line-height: 1.4; margin-top: 0.25rem; }
.membro:hover { background: rgba(255, 255, 255, 0.04); }
.membro.ligado { transform: translateY(-4px); background: color-mix(in srgb, var(--cor) 10%, transparent); box-shadow: 0 8px 22px rgba(0, 0, 0, 0.45), 0 0 0 1px var(--cor); }

@media (max-width: 860px) {
  .ao-vivo { grid-template-columns: 1fr; }
  .equipe { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
