<script setup>
import { computed } from 'vue'
import CabecalhoFerramenta from '@/componentes/CabecalhoFerramenta.vue'
import ChatPainel from '@/componentes/ChatPainel.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import { AGENTES, FERRAMENTAS, estado } from '@/servicos/orquestrador'

const agentes = Object.entries(AGENTES).map(([id, a]) => ({ id, ...a }))

const sugestoes = [
  'Quais RPGs são mais bem avaliados?',
  'Qual o preço médio dos indies?',
  'Um RPG indie de US$ 15 tende a ser bem avaliado?',
  'Gostei de Hades, o que mais jogar?',
]

// As etapas acompanham a conversa ao vivo.
const ETAPAS = [
  { texto: 'Faça a pergunta', alvo: 'etapa-chat' },
  { texto: 'Atlas distribui', alvo: 'etapa-orquestrador' },
  { texto: 'Especialistas trabalham', alvo: 'etapa-orquestrador' },
  { texto: 'Resposta pronta', alvo: 'etapa-chat' },
]
const etapaAtual = computed(() => {
  if (estado.rodando) return estado.visitados.some((a) => a !== 'agente_supervisor') ? 2 : 1
  return estado.passos.some((p) => p.tipo === 'resposta') ? 3 : 0
})
const situacao = (id) => {
  if (estado.rodando && estado.agenteAtivo === id) return 'trabalhando'
  if (estado.visitados.includes(id)) return estado.rodando ? 'participou' : 'ajudou'
  return ''
}
const ROTULO = { trabalhando: 'trabalhando agora', participou: 'já participou', ajudou: 'ajudou na última resposta' }
</script>

<template>
  <section>
    <CabecalhoFerramenta titulo="Conversar com os agentes" :etapas="ETAPAS" :atual="etapaAtual" :gerando="estado.rodando">
      Pergunte em português, do seu jeito. O <b>Atlas</b> entende o que você quer e chama quem sabe responder:
      o <b :style="{ color: AGENTES.agente_dados.cor }">Scout</b> para dados e estatísticas,
      o <b :style="{ color: AGENTES.agente_modelo.cor }">Oráculo</b> para previsões e
      o <b :style="{ color: AGENTES.agente_recomendacao.cor }">Nexus</b> para recomendações.
    </CabecalhoFerramenta>

    <div class="layout">
      <ChatPainel id="etapa-chat" class="area-chat" :sugestoes="sugestoes" altura="460px" />

      <div class="coluna">
        <OrquestradorPainel id="etapa-orquestrador" class="area-orquestrador" />

        <div class="equipe cartao">
          <div class="titulo-secao">A equipe</div>
          <article
            v-for="a in agentes" :key="a.id" class="agente"
            :class="situacao(a.id)" :style="{ '--cor': a.cor }"
          >
            <span class="avatar">{{ a.nome[0] }}</span>
            <div class="sobre">
              <strong>
                {{ a.nome }} <small>· {{ a.papel }}</small>
                <em v-if="situacao(a.id)" class="selo">{{ ROTULO[situacao(a.id)] }}</em>
              </strong>
              <p>{{ a.funcao }}</p>
              <div class="tags">
                <span v-for="f in a.ferramentas" :key="f" class="tag" :title="FERRAMENTAS[f]">{{ f }}</span>
              </div>
            </div>
          </article>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.layout { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }
.area-chat, .area-orquestrador { scroll-margin-top: 130px; }
.coluna { display: flex; flex-direction: column; gap: 1.2rem; min-width: 0; }
.equipe { padding: 1.2rem; display: flex; flex-direction: column; gap: 0.5rem; }
.agente { display: flex; gap: 0.7rem; padding: 0.55rem; border-radius: 3px; border-left: 3px solid transparent; transition: background 0.25s, border-color 0.25s, opacity 0.25s; }
.agente.trabalhando { background: color-mix(in srgb, var(--cor) 12%, transparent); border-left-color: var(--cor); }
.agente.participou, .agente.ajudou { border-left-color: color-mix(in srgb, var(--cor) 50%, transparent); }
.avatar { font-weight: 700; display: grid; place-items: center; width: 34px; height: 34px; flex-shrink: 0; border-radius: 4px; color: #fff; background: linear-gradient(135deg, var(--cor), #0e141b); }
.trabalhando .avatar { animation: pulsa 1s ease-in-out infinite; }
.sobre { min-width: 0; }
.agente strong { display: flex; align-items: center; flex-wrap: wrap; gap: 0.3rem; color: var(--cor); font-weight: 600; font-size: 0.9rem; }
.agente small { color: var(--texto-fraco); font-weight: 400; }
.selo { margin-left: auto; font-style: normal; font-size: 0.62rem; text-transform: uppercase; letter-spacing: 0.08em; padding: 0.08rem 0.35rem; border-radius: 2px; color: #0e141b; background: var(--cor); }
.agente p { margin: 0.15rem 0 0.35rem; font-size: 0.8rem; line-height: 1.4; }
.tags { display: flex; flex-wrap: wrap; gap: 0.25rem; }
.tags .tag { cursor: help; }
@keyframes pulsa { 50% { box-shadow: 0 0 0 5px color-mix(in srgb, var(--cor) 25%, transparent); } }
@media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }
</style>
