<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { AGENTES, FERRAMENTAS, TIPOS_PASSO, estado } from '@/servicos/orquestrador'
import InfoBotao from '@/componentes/InfoBotao.vue'
import EnvelopesLista from '@/componentes/EnvelopesLista.vue'
import MetricasCartoes from '@/componentes/MetricasCartoes.vue'
import PlanoEquipe from '@/componentes/PlanoEquipe.vue'
import { t } from '@/i18n'

const props = defineProps({
  // recolhivel: o corpo (diagrama + passos) pode ser escondido; o status e o "agora" continuam visíveis.
  recolhivel: { type: Boolean, default: false },
  abertoInicial: { type: Boolean, default: true },
})
const aberto = ref(!props.recolhivel || props.abertoInicial)

const totalAgentes = Object.keys(AGENTES).length

const lista = ref(null)

const nos = [
  { id: 'agente_supervisor', x: 150, y: 28 },
  { id: 'agente_dados', x: 50, y: 112 },
  { id: 'agente_modelo', x: 150, y: 112 },
  { id: 'agente_recomendacao', x: 250, y: 112 },
]

// Chave do status (também é a classe da luz); o texto vem do idioma atual.
const status = computed(() => {
  if (estado.rodando) return 'executando'
  if (estado.passos.some((p) => p.status === 'erro')) return 'erro'
  if (estado.passos.length) return 'concluido'
  return 'ocioso'
})
const statusTexto = computed(() => t(`orquestrador.painel.status.${status.value}`))

// Frase sobre o que está acontecendo agora (ou o que aconteceu).
const agora = computed(() => {
  if (estado.rodando) {
    const ativo = AGENTES[estado.agenteAtivo]
    const ultimo = estado.passos[estado.passos.length - 1]
    if (ultimo?.tipo === 'ferramenta') {
      return t('orquestrador.painel.agoraFerramenta', {
        nome: AGENTES[ultimo.agente]?.nome, ferramenta: ultimo.ferramenta, explicacao: FERRAMENTAS[ultimo.ferramenta] ?? ultimo.detalhe,
      })
    }
    if (ativo) return t('orquestrador.painel.agoraAgente', { nome: ativo.nome, papel: ativo.papel.toLowerCase() })
    return t('orquestrador.painel.agoraIniciando')
  }
  return ''
})

// Resumo em linguagem natural depois que termina.
const resumo = computed(() => {
  if (estado.rodando || !estado.passos.length) return null
  const especialistas = estado.visitados.filter((a) => a !== 'agente_supervisor').map((a) => AGENTES[a]?.nome)
  const ferramentas = [...new Set(estado.passos.filter((p) => p.tipo === 'ferramenta').map((p) => p.ferramenta))]
  if (estado.passos.some((p) => p.status === 'erro')) return t('orquestrador.painel.resumoErro')
  let texto = t('orquestrador.painel.resumoInicio')
  if (especialistas.length) texto += t('orquestrador.painel.resumoEncaminhou', { nomes: especialistas.join(t('orquestrador.painel.resumoE')) })
  texto += '.'
  if (ferramentas.length) texto += t('orquestrador.painel.resumoFerramentas', { lista: ferramentas.join(', ') })
  return t('orquestrador.painel.resumoPronto', { texto, s: (estado.duracao / 1000).toFixed(1) })
})

const segundos = (ms) => `+${(ms / 1000).toFixed(1)}s`

const classeNo = (id) => ({
  ativo: estado.agenteAtivo === id,
  visitado: estado.visitados.includes(id),
})

const arestaAtiva = (destino) =>
  estado.visitados.includes(destino) && estado.visitados.includes('agente_supervisor')

const explicacao = (p) => (p.tipo === 'ferramenta' ? FERRAMENTAS[p.ferramenta] : null)

watch(
  () => estado.passos.length,
  async () => {
    await nextTick()
    if (lista.value) lista.value.scrollTop = lista.value.scrollHeight
  },
)
</script>

<template>
  <section class="painel" :class="{ rodando: estado.rodando }">
    <header>
      <span class="led" :class="status" />
      <strong>{{ t('orquestrador.painel.titulo') }}</strong>
      <span class="status">{{ statusTexto }}<template v-if="estado.passos.length"> · {{ t('orquestrador.painel.passos', { n: estado.passos.length }) }}</template></span>
      <button v-if="recolhivel" type="button" class="alternar" :aria-expanded="aberto" @click="aberto = !aberto">
        {{ aberto ? t('orquestrador.painel.ocultar') : t('orquestrador.painel.verPassos') }}
      </button>
      <InfoBotao :titulo="t('orquestrador.painel.infoTitulo')">
        <p v-html="t('orquestrador.painel.info1')" />
        <ul>
          <li v-html="t('orquestrador.painel.infoDiagrama')" />
          <li v-for="(tp, k) in TIPOS_PASSO" :key="k"><b>{{ tp.rotulo }}</b>: {{ tp.texto }}.</li>
          <li v-html="t('orquestrador.painel.infoTempo')" />
        </ul>
      </InfoBotao>
    </header>

    <p v-if="!aberto && agora" class="agora"><span class="spinner" /> {{ agora }}</p>
    <p v-else-if="!aberto && resumo" class="resumo">{{ resumo }}</p>
    <p v-else-if="!aberto" class="intro fechado">{{ t('orquestrador.painel.fechado') }}</p>

    <div v-show="aberto" class="corpo">
      <p class="intro" v-html="t('orquestrador.painel.intro')" />

      <!-- Grafo dos agentes -->
      <svg class="grafo" viewBox="0 0 300 172">
        <defs>
          <filter id="brilho"><feGaussianBlur stdDeviation="3" /></filter>
        </defs>
        <line
          v-for="n in nos.slice(1)" :key="'l' + n.id"
          :x1="nos[0].x" :y1="nos[0].y + 30" :x2="n.x" :y2="n.y - 14"
          class="aresta" :class="{ ligada: arestaAtiva(n.id), fluxo: estado.agenteAtivo === n.id }"
          :style="{ stroke: arestaAtiva(n.id) ? AGENTES[n.id].cor : undefined }"
        />
        <!-- Análise cruzada: o Nexus lê as métricas do Scout -->
        <g v-if="estado.plano?.analise_cruzada" class="cruzada" :class="{ ativa: estado.agenteAtivo === 'agente_recomendacao' && estado.visitados.includes('agente_dados') }">
          <path d="M 50 146 Q 150 176 250 146" />
          <text x="150" y="168" text-anchor="middle">{{ t('orquestrador.painel.cruzada') }}</text>
        </g>
        <g v-for="n in nos" :key="n.id" class="no" :class="classeNo(n.id)">
          <title>{{ AGENTES[n.id].nome }} · {{ AGENTES[n.id].papel }}: {{ AGENTES[n.id].funcao }}</title>
          <rect
            v-if="estado.agenteAtivo === n.id"
            :x="n.x - 46" :y="n.y - 16" width="92" height="32" rx="4"
            :fill="AGENTES[n.id].cor" filter="url(#brilho)" class="aura"
          />
          <rect
            :x="n.x - 44" :y="n.y - 14" width="88" height="28" rx="3"
            class="caixa" :style="{ stroke: classeNo(n.id).visitado ? AGENTES[n.id].cor : undefined }"
          />
          <text :x="n.x" :y="n.y + 4" text-anchor="middle"
                :fill="classeNo(n.id).visitado ? AGENTES[n.id].cor : '#5b6875'">
            {{ AGENTES[n.id].nome }}
          </text>
          <text :x="n.x" :y="n.y + 25" text-anchor="middle" class="papel">{{ AGENTES[n.id].papel }}</text>
        </g>
      </svg>

      <p v-if="estado.pergunta" class="pergunta" :title="estado.pergunta">{{ t('orquestrador.painel.pedido', { pergunta: estado.pergunta }) }}</p>
      <p v-if="agora" class="agora"><span class="spinner" /> {{ agora }}</p>

      <PlanoEquipe v-if="estado.plano" class="bloco" :plano="estado.plano" :visitados="estado.visitados"
                   :ativo="estado.agenteAtivo" :rodando="estado.rodando" />

      <div v-if="estado.metricas.length" class="bloco">
        <div class="rotulo-bloco">{{ t('orquestrador.painel.metricasCalculadas') }}</div>
        <MetricasCartoes :grupos="estado.metricas" compacto />
      </div>

      <EnvelopesLista v-if="estado.envelopes.length || estado.modo === 'api'" class="bloco"
                      :envelopes="estado.envelopes" :modelo="estado.modelo" />

      <!-- Linha do tempo dos passos -->
      <ol ref="lista" class="passos">
        <li v-if="!estado.passos.length" class="vazio">
          
          <span>{{ t('orquestrador.painel.vazio') }}</span>
          <small>{{ t('orquestrador.painel.vazioTexto') }}</small>
        </li>
        <li v-for="p in estado.passos" :key="p.id" :class="['passo', p.status]">
          <span
            class="sigla" :title="AGENTES[p.agente]?.nome ?? t('orquestrador.painel.sistema')"
            :style="{ color: AGENTES[p.agente]?.cor, borderColor: AGENTES[p.agente]?.cor }"
          >{{ AGENTES[p.agente]?.nome?.[0] ?? '·' }}</span>
          <div class="texto">
            <div class="linha">
              <span class="titulo">
                <span class="tipo" :class="p.tipo">{{ TIPOS_PASSO[p.tipo]?.rotulo ?? p.tipo }}</span>
                {{ p.titulo }}
              </span>
              <span class="tempo">{{ segundos(p.tempo) }}</span>
            </div>
            <div v-if="explicacao(p)" class="explicacao">{{ explicacao(p) }}</div>
            <div v-if="p.detalhe" class="detalhe">{{ p.detalhe }}</div>
          </div>
          <span class="marca-passo">
            <span v-if="p.status === 'rodando'" class="spinner" />
            <i v-else class="feito" :title="p.status === 'erro' ? t('orquestrador.painel.erro') : t('orquestrador.painel.concluido')" />
          </span>
        </li>
      </ol>

      <p v-if="resumo" class="resumo">{{ resumo }}</p>

      <footer>
        <span>{{ t('orquestrador.painel.totalPassos', { n: estado.passos.length }) }}</span>
        <span>{{ t('orquestrador.painel.totalAgentes', { n: estado.visitados.length, total: totalAgentes }) }}</span>
        <span v-if="!estado.rodando && estado.duracao">{{ t('orquestrador.painel.totalTempo', { s: (estado.duracao / 1000).toFixed(1) }) }}</span>
      </footer>
    </div>
  </section>
</template>

<style scoped>
.painel {
  background: linear-gradient(180deg, #1e2a38 0%, #121a23 100%);
  border: 1px solid #000;
  border-radius: 4px;
  box-shadow: 0 0 0 1px #2f4256, 0 10px 30px rgba(0, 0, 0, 0.7);
  font-size: 0.82rem;
}
.painel.rodando { box-shadow: 0 0 0 1px var(--destaque), 0 0 18px rgba(102, 192, 244, 0.35), 0 10px 30px rgba(0, 0, 0, 0.7); }

header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.7rem;
  background: linear-gradient(90deg, #2a475e, #1b2838);
  border-radius: 4px 4px 0 0;
}
.icone-topo { color: var(--destaque); }
header strong { color: #fff; letter-spacing: 0.12em; font-size: 0.75rem; }
.status { margin-left: auto; color: var(--texto-fraco); font-size: 0.68rem; letter-spacing: 0.08em; }
.alternar { background: rgba(102, 192, 244, 0.12); color: var(--destaque); border: 1px solid rgba(102, 192, 244, 0.3); border-radius: 2px; padding: 0.15rem 0.5rem; font-size: 0.7rem; cursor: pointer; }
.alternar:hover { background: var(--destaque); color: #fff; }
.intro.fechado { padding: 0.5rem 0.7rem; }
header :deep(.balao) { left: auto; right: 0; transform: none; }

.led { width: 8px; height: 8px; border-radius: 50%; background: #5b6875; }
.led.executando { background: var(--destaque); box-shadow: 0 0 8px var(--destaque); animation: pisca 0.8s infinite alternate; }
.led.concluído { background: var(--verde); box-shadow: 0 0 6px var(--verde); }
.led.erro { background: var(--vermelho); }

.intro { margin: 0; padding: 0.5rem 0.7rem 0; color: var(--texto-fraco); font-size: 0.76rem; line-height: 1.4; }
.intro b { color: var(--destaque); }

.grafo { display: block; width: 100%; height: 140px; background: radial-gradient(circle at 50% 40%, rgba(102,192,244,0.08), transparent 70%); }
.aresta { stroke: #2f3e4e; stroke-width: 2; transition: stroke 0.3s; }
.aresta.fluxo { stroke-dasharray: 6 4; animation: fluxo 0.6s linear infinite; }
.caixa { fill: #0e141b; stroke: #2f3e4e; stroke-width: 1.5; transition: stroke 0.3s; }
.no text { font-size: 11px; font-weight: 600; letter-spacing: 0.04em; transition: fill 0.3s; }
.no text.papel { font-size: 8px; font-weight: 400; fill: #8f98a0; letter-spacing: 0.02em; }
.aura { opacity: 0.55; animation: pulso 1s ease-in-out infinite alternate; }

.pergunta, .agora {
  margin: 0;
  padding: 0.3rem 0.7rem;
  display: flex; align-items: center; gap: 0.4rem;
  border-top: 1px solid #0b1016;
  background: rgba(0, 0, 0, 0.25);
}
.pergunta { color: var(--destaque); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.agora { color: #e5eef5; font-size: 0.76rem; line-height: 1.35; border-bottom: 1px solid #0b1016; }

.passos { list-style: none; margin: 0; padding: 0.4rem; max-height: 320px; overflow-y: auto; }
.vazio { display: flex; flex-direction: column; align-items: center; gap: 0.4rem; color: var(--texto-fraco); padding: 1rem 0.6rem; text-align: center; line-height: 1.4; }
.vazio .icone { opacity: 0.4; color: var(--destaque); }
.vazio span { color: var(--texto); }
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
.sigla { font-size: 0.7rem; font-weight: 700; display: grid; place-items: center; width: 22px; height: 22px; flex-shrink: 0; border: 1px solid; border-radius: 3px; color: var(--texto-fraco); background: rgba(0, 0, 0, 0.3); }
.texto { flex: 1; min-width: 0; }
.linha { display: flex; justify-content: space-between; gap: 0.5rem; }
.titulo { color: #e5eef5; display: flex; align-items: center; gap: 0.35rem; flex-wrap: wrap; }
.tipo { font-size: 0.6rem; text-transform: uppercase; letter-spacing: 0.08em; padding: 0.05rem 0.3rem; border-radius: 2px; background: rgba(143, 152, 160, 0.18); color: var(--texto-fraco); }
.tipo.roteamento { background: rgba(102, 192, 244, 0.15); color: var(--destaque); }
.tipo.ferramenta { background: rgba(183, 124, 242, 0.18); color: var(--roxo); }
.tipo.agente_fim, .tipo.resposta { background: rgba(164, 208, 7, 0.15); color: var(--verde); }
.tipo.erro { background: rgba(240, 124, 124, 0.15); color: var(--vermelho); }
.tempo { color: #5b6875; font-family: Consolas, monospace; font-size: 0.7rem; }
.explicacao { color: #b9c6d2; font-size: 0.74rem; margin-top: 0.15rem; line-height: 1.35; }
.detalhe { color: var(--texto-fraco); font-size: 0.72rem; margin-top: 0.1rem; overflow-wrap: anywhere; font-family: Consolas, monospace; }
.marca-passo { width: 14px; display: flex; justify-content: center; color: var(--verde); margin-top: 3px; }
.feito { width: 8px; height: 8px; border-radius: 50%; background: currentColor; }
.erro .marca-passo, .erro .titulo { color: var(--vermelho); }
.spinner { display: inline-block; flex-shrink: 0; width: 10px; height: 10px; border: 2px solid var(--destaque); border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }

.resumo { display: flex; gap: 0.45rem; align-items: flex-start; margin: 0; padding: 0.55rem 0.7rem; border-top: 1px solid #0b1016; background: rgba(164, 208, 7, 0.07); color: #d6e6b0; font-size: 0.78rem; line-height: 1.4; }
.resumo .icone { color: var(--verde); margin-top: 2px; }

footer { display: flex; gap: 1rem; padding: 0.4rem 0.7rem; border-top: 1px solid #0b1016; color: #5b6875; font-size: 0.7rem; }

@keyframes pisca { to { opacity: 0.35; } }
@keyframes pulso { to { opacity: 0.15; } }
@keyframes gira { to { transform: rotate(360deg); } }
@keyframes fluxo { to { stroke-dashoffset: -10; } }
.cruzada path { fill: none; stroke: #ff8f4d; stroke-width: 1.4; stroke-dasharray: 4 4; opacity: 0.55; }
.cruzada text { fill: #ff8f4d; font-size: 8.5px; opacity: 0.8; }
.cruzada.ativa path { opacity: 1; animation: fluxo 0.6s linear infinite; }
.bloco { margin: 0.2rem 0.75rem 0.7rem; }
.rotulo-bloco { font-size: 0.66rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--destaque); margin-bottom: 0.35rem; font-weight: 600; }
@keyframes entra { from { opacity: 0; transform: translateX(8px); } }
</style>
