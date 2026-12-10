<script setup>
import { computed, ref } from 'vue'
import BotaoOrquestrador from '@/componentes/BotaoOrquestrador.vue'
import CabecalhoFerramenta from '@/componentes/CabecalhoFerramenta.vue'
import ChatPainel from '@/componentes/ChatPainel.vue'
import Icone from '@/componentes/Icone.vue'
import InfoBotao from '@/componentes/InfoBotao.vue'
import JanelaPopup from '@/componentes/JanelaPopup.vue'
import MetricasCartoes from '@/componentes/MetricasCartoes.vue'
import { AGENTES, FERRAMENTAS, estado } from '@/servicos/orquestrador'

const agentes = Object.entries(AGENTES).map(([id, a]) => ({ id, ...a }))
const orquestrador = ref(null) // BotaoOrquestrador: abre o pop-up do orquestrador
const popupEquipe = ref(false)
const popupChat = ref(false)
const janelaChat = ref(null)
const abrirChat = () => { popupChat.value = true; janelaChat.value?.restaurar() } // restaura se estiver minimizado
const popupMetricas = ref(false)

const sugestoes = [
  'Quais RPGs são mais bem avaliados?',
  'Compare as métricas de RPG e Estratégia',
  'Qual o preço médio dos indies?',
  'Um RPG indie de US$ 15 tende a ser bem avaliado?',
  'Gostei de Hades, o que mais jogar?',
]

// As etapas acompanham a conversa ao vivo.
const ETAPAS = [
  { texto: 'Faça a pergunta', acao: abrirChat },
  { texto: 'Atlas planeja', acao: () => orquestrador.value?.abrir() },
  { texto: 'Equipe calcula as métricas', acao: () => { popupMetricas.value = true } },
  { texto: 'Resposta pronta', acao: abrirChat },
]
const etapaAtual = computed(() => {
  if (estado.rodando) return estado.visitados.some((a) => a !== 'agente_supervisor') ? 2 : 1
  return estado.passos.some((p) => p.tipo === 'resposta') ? 3 : 0
})
const totalMetricas = computed(() => estado.metricas.reduce((n, g) => n + g.itens.length, 0))
const temResposta = computed(() => estado.passos.some((p) => p.tipo === 'resposta'))

// Texto de status nos cartões que abrem os pop-ups.
const statusChat = computed(() => {
  if (estado.rodando) return `${AGENTES[estado.agenteAtivo]?.nome ?? 'Atlas'} está trabalhando na resposta...`
  if (temResposta.value) return 'Resposta pronta. Abra para ler ou fazer outra pergunta.'
  return 'Pergunte sobre jogos, preços, avaliações e recomendações.'
})
const statusMetricas = computed(() => {
  if (totalMetricas.value) return `${totalMetricas.value} números calculados na última pergunta.`
  if (estado.rodando) return 'Os agentes estão calculando os números...'
  return 'Os números aparecem aqui depois da primeira pergunta.'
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
    <CabecalhoFerramenta titulo="Conversar com os agentes" :etapas="ETAPAS" :atual="etapaAtual" :gerando="estado.rodando" />

    <div class="barra-acoes">
      <BotaoOrquestrador ref="orquestrador" />
      <button type="button" class="botao-pilula" @click="popupEquipe = true">
        <Icone nome="usuarios" :tamanho="16" />
        <span class="nome">A equipe</span>
        <small>{{ agentes.length }} agentes</small>
      </button>
    </div>

    <!-- Cada parte abre no seu pop-up -->
    <div class="portas">
      <button type="button" class="porta cartao" :class="{ ativo: estado.rodando }" style="--cor: #a4d007" @click="abrirChat">
        <span class="icone-porta"><span v-if="estado.rodando" class="giro" /><Icone v-else nome="chat" :tamanho="26" /></span>
        <strong>Conversa com os agentes</strong>
        <small>{{ statusChat }}</small>
        <span class="abrir">{{ temResposta ? 'Ver conversa' : 'Começar conversa' }} <Icone nome="seta-dir" :tamanho="14" /></span>
      </button>
      <button type="button" class="porta cartao" :class="{ ativo: estado.rodando && !totalMetricas }" style="--cor: #66c0f4" @click="popupMetricas = true">
        <span class="icone-porta"><Icone nome="calculadora" :tamanho="26" /></span>
        <strong>Métricas e dados <em v-if="totalMetricas" class="contagem">{{ totalMetricas }}</em></strong>
        <small>{{ statusMetricas }}</small>
        <span class="abrir">Ver métricas <Icone nome="seta-dir" :tamanho="14" /></span>
      </button>
    </div>

    <JanelaPopup ref="janelaChat" v-model="popupChat" titulo="Conversa com os agentes" minimizavel cor="#a4d007" tamanho="g"
                 subtitulo="O Atlas chama o agente certo para cada pergunta">
      <ChatPainel :sugestoes="sugestoes" altura="420px" class="sem-moldura" />
    </JanelaPopup>

    <JanelaPopup v-model="popupMetricas" titulo="Métricas e dados" tamanho="g"
                 :subtitulo="totalMetricas ? `${totalMetricas} números calculados direto do dataset e do modelo` : 'Direto do dataset e do modelo'">
      <MetricasCartoes v-if="estado.metricas.length" :grupos="estado.metricas" />
      <p v-else-if="estado.rodando" class="espera carregando"><span class="giro" /> Os agentes estão calculando os números...</p>
      <p v-else class="espera">
        Os números que o <b>Scout</b>, o <b>Oráculo</b> e o <b>Nexus</b> calcularem aparecem aqui, direto do dataset e do modelo:
        avaliação média, % bem avaliados, preços, chance prevista, similaridade...
      </p>
    </JanelaPopup>

    <JanelaPopup v-model="popupEquipe" titulo="A equipe" tamanho="m"
                 subtitulo="Quem trabalha em cada pergunta e com quais ferramentas">
        <template #info>
          <InfoBotao titulo="Como a equipe trabalha">
            <p>Pergunte em português, do seu jeito. O <b>Atlas</b> monta um plano e divide o trabalho:</p>
            <ul>
              <li>o <b :style="{ color: AGENTES.agente_dados.cor }">Scout</b> levanta dados e métricas;</li>
              <li>o <b :style="{ color: AGENTES.agente_modelo.cor }">Oráculo</b> faz previsões;</li>
              <li>o <b :style="{ color: AGENTES.agente_recomendacao.cor }">Nexus</b> recomenda jogos e analisa os números do Scout.</li>
            </ul>
            <p>No fim, o Atlas junta tudo na resposta do chat.</p>
          </InfoBotao>
        </template>
        <div class="equipe">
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
    </JanelaPopup>
  </section>
</template>

<style scoped>
.portas { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.2rem; }
.porta {
  display: flex; flex-direction: column; align-items: flex-start; gap: 0.5rem; padding: 1.6rem; min-height: 220px; text-align: left; cursor: pointer;
  color: var(--texto); border-top: 3px solid var(--cor); transition: transform 0.15s, box-shadow 0.15s;
}
.porta:hover { transform: translateY(-3px); box-shadow: 0 10px 26px rgba(0, 0, 0, 0.5), 0 0 0 1px var(--cor); }
.porta.ativo { box-shadow: 0 0 0 1px var(--cor), 0 0 22px color-mix(in srgb, var(--cor) 30%, transparent); }
.icone-porta {
  display: grid; place-items: center; width: 54px; height: 54px; border-radius: 10px; margin-bottom: 0.4rem;
  color: var(--cor); background: color-mix(in srgb, var(--cor) 14%, transparent); border: 1px solid color-mix(in srgb, var(--cor) 35%, transparent);
}
.icone-porta .giro { width: 22px; height: 22px; border-color: var(--cor); border-right-color: transparent; }
.porta strong { display: flex; align-items: center; gap: 0.5rem; color: #fff; font-size: 1.2rem; font-weight: 600; }
.porta small { color: var(--texto-fraco); font-size: 0.86rem; line-height: 1.45; }
.contagem { font-style: normal; font-size: 0.72rem; padding: 0.1rem 0.45rem; border-radius: 999px; color: #0e141b; background: var(--cor); }
.abrir { margin-top: auto; display: inline-flex; align-items: center; gap: 0.3rem; color: var(--cor); font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.08em; }
.porta:hover .abrir .icone { transform: translateX(3px); transition: transform 0.15s; }
.cartao.sem-moldura { background: none; border: none; box-shadow: none; padding: 0; }
@media (max-width: 700px) { .portas { grid-template-columns: 1fr; } .porta { min-height: 0; } }
.espera { margin: 0; font-size: 0.8rem; color: var(--texto-fraco); line-height: 1.5; }
.espera.carregando { display: flex; gap: 0.45rem; align-items: center; }
.espera b { color: var(--texto); }
.giro { flex: none; width: 12px; height: 12px; border: 2px solid var(--destaque); border-right-color: transparent; border-radius: 50%; animation: girar 0.7s linear infinite; }
.equipe { display: flex; flex-direction: column; gap: 0.5rem; }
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
</style>
