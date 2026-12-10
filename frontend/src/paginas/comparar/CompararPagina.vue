<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import AtalhoPopup from '@/componentes/AtalhoPopup.vue'
import BotaoOrquestrador from '@/componentes/BotaoOrquestrador.vue'
import BuscaJogo from '@/componentes/BuscaJogo.vue'
import CabecalhoFerramenta from '@/componentes/CabecalhoFerramenta.vue'
import CapaJogo from '@/componentes/CapaJogo.vue'
import ChatPainel from '@/componentes/ChatPainel.vue'
import GeneroTag from '@/componentes/GeneroTag.vue'
import Icone from '@/componentes/Icone.vue'
import InfoBotao from '@/componentes/InfoBotao.vue'
import InsightsLista from '@/componentes/InsightsLista.vue'
import JanelaPopup from '@/componentes/JanelaPopup.vue'
import ProgressoGeracao from '@/componentes/ProgressoGeracao.vue'
import { preverAvaliacao } from '@/servicos/api'
import { GENEROS, JOGOS_DEMO } from '@/servicos/dadosDemo'
import { contextoComparacao, insightsComparacao, linhasComparacao } from '@/servicos/insights'
import { AGENTES, estado, executarTarefaDemo, reproduzirPassosDaApi } from '@/servicos/orquestrador'
import { criarProgresso, esperar, rolarSeEscondido } from '@/servicos/progresso'

const COR_A = '#66c0f4'
const COR_B = '#ff8f4d'

// Pop-up aberto: 'a' | 'b' (escolher o jogo) | 'tabela' | 'insights' | null
const popup = ref(null)
const abrir = (nome) => { popup.value = nome }
const aberto = (nome) => computed({
  get: () => popup.value === nome,
  set: (v) => { popup.value = v ? nome : null },
})
const popupTabela = aberto('tabela')
const popupInsights = aberto('insights')
// O chat é independente dos outros pop-ups: pode ficar minimizado enquanto eles abrem.
const popupChat = ref(false)
const janelaChat = ref(null)
const abrirChat = () => { popupChat.value = true; janelaChat.value?.restaurar() }

// Jogos para escolher com um clique dentro do pop-up de busca.
const RAPIDOS = JOGOS_DEMO.slice(0, 8)
function escolher(lado, jogo) {
  if (!jogo) return
  if (lado === 'a') jogoA.value = jogo
  else jogoB.value = jogo
  popup.value = null
}

const ETAPAS_PAGINA = [
  { texto: 'Escolha os jogos', acao: () => abrir(jogoA.value ? 'b' : 'a') },
  { texto: 'Compare', alvo: 'etapa-resultado' },
  { texto: 'Veja os insights', acao: () => abrir('insights') },
  { texto: 'Pergunte no chat', acao: () => abrirChat() },
]
const ETAPAS_GERACAO = [
  { id: 'api', texto: 'Enviando os dois jogos para o modelo', dica: 'Se o servidor estava dormindo (plano gratuito), a primeira resposta pode levar até ~50 s.' },
  { id: 'agentes', texto: `${AGENTES.agente_dados.nome} e ${AGENTES.agente_modelo.nome} analisando os dois jogos` },
  { id: 'metricas', texto: 'Comparando as métricas lado a lado' },
  { id: 'insights', texto: 'Montando os insights' },
]

const jogoA = ref(null)
const jogoB = ref(null)
const comparado = ref(null) // { a, b, prevA, prevB, modo }
const aviso = ref('')
const aguardandoApi = ref(false)
const progresso = criarProgresso()
const painelResultado = ref(null)
const destacar = ref(false)
let timerDestaque

// Trocar um dos jogos apaga a comparação anterior.
watch([jogoA, jogoB], () => { if (!progresso.estado.ativo) comparado.value = null })

function exemplo() {
  jogoA.value = JOGOS_DEMO.find((j) => j.nome === 'Hades')
  jogoB.value = JOGOS_DEMO.find((j) => j.nome === 'Hollow Knight')
}

function inverter() {
  [jogoA.value, jogoB.value] = [jogoB.value, jogoA.value]
}

// A ficha do jogo não tem idade, conquistas e multiplayer: usamos os valores neutros.
const corpoDoJogo = (j) => ({
  generos: j.generos.filter((g) => GENEROS.includes(g)),
  plataformas: j.plataformas,
  preco: j.preco,
  ano: Math.min(Math.max(j.ano, 1997), 2035),
  idade_minima: 0,
  conquistas: 0,
  multiplayer: false,
})

// Simulação local quando a API está fora: só para a tela funcionar.
const previsaoLocal = (j) => ({ probabilidade: Math.min(0.95, Math.max(0.05, 0.35 + j.plataformas.length * 0.08 + (j.preco > 0 && j.preco < 30 ? 0.1 : 0) + (j.generos.includes('Indie') ? 0.08 : 0))), passos: [] })

const rotuloModelo = (j, prefixo) => (passo) => ({ ...passo, detalhe: `${prefixo} ${j.nome}: ${passo.detalhe}` })

async function comparar() {
  if (!podeComparar.value || enviando.value) return
  popup.value = null
  popupChat.value = false
  const a = jogoA.value
  const b = jogoB.value
  aviso.value = ''
  comparado.value = null
  destacar.value = false
  const titulo = `Comparar: ${a.nome} × ${b.nome}`
  const inicio = [
    { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Pedido de comparação entre dois jogos' },
    { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_dados', detalhe: 'Buscar as métricas dos dois jogos' },
    { tipo: 'agente_inicio', agente: 'agente_dados', detalhe: 'Consultando o dataset' },
    { tipo: 'ferramenta', agente: 'agente_dados', ferramenta: 'buscar_jogos', detalhe: `${a.nome} e ${b.nome} encontrados` },
    { tipo: 'ferramenta', agente: 'agente_dados', ferramenta: 'estatisticas', detalhe: `diferença de avaliação: ${Math.abs(a.avaliacao - b.avaliacao)} pontos` },
    { tipo: 'agente_fim', agente: 'agente_dados', detalhe: 'Métricas entregues ao supervisor' },
    { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_modelo', detalhe: 'Prever a avaliação de cada perfil' },
    { tipo: 'agente_inicio', agente: 'agente_modelo', detalhe: 'Rodando o modelo para os dois jogos' },
  ]
  const fim = [
    { tipo: 'agente_fim', agente: 'agente_modelo', detalhe: 'Previsões prontas' },
    { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Comparação enviada para a tela' },
  ]

  progresso.iniciar('api')
  await nextTick()
  rolarSeEscondido(painelResultado.value)

  let resultado
  try {
    aguardandoApi.value = true
    const [prevA, prevB] = await Promise.all([preverAvaliacao(corpoDoJogo(a)), preverAvaliacao(corpoDoJogo(b))])
      .finally(() => { aguardandoApi.value = false })
    progresso.marcar('agentes')
    const soModelo = (r) => r.passos.filter((p) => p.agente === 'agente_modelo' && p.tipo === 'ferramenta' && p.ferramenta === 'prever_bem_avaliado')
    await reproduzirPassosDaApi(titulo, [
      ...inicio,
      ...soModelo(prevA).map(rotuloModelo(a, 'A ·')),
      ...soModelo(prevB).map(rotuloModelo(b, 'B ·')),
      ...fim,
    ])
    resultado = { a, b, prevA, prevB, modo: 'api' }
  } catch (erro) {
    aviso.value = `API indisponível (${erro.message}). A previsão do modelo abaixo é uma simulação.`
    const prevA = previsaoLocal(a)
    const prevB = previsaoLocal(b)
    progresso.marcar('agentes')
    await executarTarefaDemo(titulo, [
      ...inicio.map((e) => [350, e]),
      [500, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever_bem_avaliado', detalhe: `A · ${a.nome}: ${Math.round(prevA.probabilidade * 100)}% (simulação)` }],
      [500, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever_bem_avaliado', detalhe: `B · ${b.nome}: ${Math.round(prevB.probabilidade * 100)}% (simulação)` }],
      ...fim.map((e) => [250, e]),
    ])
    resultado = { a, b, prevA, prevB, modo: 'demo' }
  }

  progresso.marcar('metricas')
  comparado.value = resultado
  await esperar(350)
  progresso.marcar('insights')
  await esperar(350)
  progresso.concluir()

  destacar.value = true
  clearTimeout(timerDestaque)
  timerDestaque = setTimeout(() => { destacar.value = false }, 6000)
}

const linhas = computed(() => (comparado.value ? linhasComparacao(comparado.value.a, comparado.value.b, comparado.value.prevA, comparado.value.prevB) : []))
const placar = computed(() => ({
  a: linhas.value.filter((l) => l.melhor === 'a').length,
  b: linhas.value.filter((l) => l.melhor === 'b').length,
}))
const insights = computed(() => (comparado.value ? insightsComparacao(comparado.value.a, comparado.value.b, comparado.value.prevA, comparado.value.prevB) : []))
const contexto = computed(() => (comparado.value ? contextoComparacao(comparado.value.a, comparado.value.b, comparado.value.prevA, comparado.value.prevB) : ''))
const sugestoesChat = computed(() => (comparado.value
  ? ['Qual dos dois vale mais a pena?', 'Por que o modelo errou (ou acertou)?', 'O que eles têm em comum?', `Jogos parecidos com ${comparado.value.a.nome}?`]
  : []))

const gerando = computed(() => progresso.estado.ativo)
const etapaAtual = computed(() => {
  if (gerando.value) return comparado.value ? 2 : 1
  if (comparado.value) return 3
  return 0
})
const mesmoJogo = computed(() => jogoA.value && jogoB.value && jogoA.value.id === jogoB.value.id)
const podeComparar = computed(() => jogoA.value && jogoB.value && !mesmoJogo.value)
const enviando = computed(() => estado.rodando || aguardandoApi.value || gerando.value)
const vencedor = computed(() => {
  if (!comparado.value || placar.value.a === placar.value.b) return null
  return placar.value.a > placar.value.b ? { nome: comparado.value.a.nome, cor: COR_A } : { nome: comparado.value.b.nome, cor: COR_B }
})
</script>

<template>
  <section>
    <CabecalhoFerramenta titulo="Comparar dois jogos" :etapas="ETAPAS_PAGINA" :atual="etapaAtual" :gerando="gerando" />

    <div class="barra-acoes">
      <BotaoOrquestrador />
      <button type="button" class="botao-pilula" :disabled="!comparado || gerando" @click="abrirChat()">
        <Icone nome="chat" :tamanho="16" />
        <span class="nome">Chat</span>
        <small>{{ comparado && !gerando ? 'pergunte sobre a comparação' : 'abre após comparar' }}</small>
      </button>
    </div>

    <div class="layout">
      <!-- 1. Escolha: cada lado abre o pop-up de busca -->
      <div id="etapa-entrada" class="cartao bloco escolha">
        <div class="titulo-secao"><span class="num-etapa">1</span> Escolha os jogos</div>

        <div class="duelo">
          <button
            v-for="lado in ['a', 'b']" :key="lado" type="button" class="vaga"
            :class="{ vazia: !(lado === 'a' ? jogoA : jogoB) }"
            :style="{ '--cor': lado === 'a' ? COR_A : COR_B, order: lado === 'a' ? 0 : 2 }"
            :disabled="enviando" @click="abrir(lado)"
          >
            <span class="lado-rotulo">Jogo {{ lado.toUpperCase() }}</span>
            <template v-if="lado === 'a' ? jogoA : jogoB">
              <CapaJogo :jogo="lado === 'a' ? jogoA : jogoB" />
              <strong>{{ (lado === 'a' ? jogoA : jogoB).nome }}</strong>
              <small>{{ (lado === 'a' ? jogoA : jogoB).ano }} · {{ (lado === 'a' ? jogoA : jogoB).avaliacao }}% positivas</small>
              <span class="trocar">Trocar jogo</span>
            </template>
            <template v-else>
              <span class="mais">+</span>
              <strong>Escolher jogo</strong>
              <small>Clique para buscar</small>
            </template>
          </button>

          <div class="versus">
            <span>VS</span>
            <button v-if="jogoA || jogoB" type="button" class="inverter" title="Trocar A e B" :disabled="enviando" @click="inverter">⇄</button>
          </div>
        </div>

        <p v-if="mesmoJogo" class="aviso">Escolha dois jogos diferentes.</p>
        <div class="botoes">
          <button class="btn btn-verde grande" :disabled="!podeComparar || enviando" @click="comparar">
            <span v-if="enviando" class="spinner" />
            {{ enviando ? 'Comparando...' : comparado ? 'Comparar de novo' : 'Comparar' }}
          </button>
          <button v-if="!jogoA && !jogoB" type="button" class="btn btn-escuro" @click="exemplo">Usar exemplo</button>
        </div>
      </div>

      <!-- 2. Resultado: placar aqui; tabela, insights e chat em pop-ups -->
      <div id="etapa-resultado" ref="painelResultado" class="cartao bloco resultado" :class="{ novo: destacar }">
        <div class="titulo-secao"><span class="num-etapa">2</span> Resultado
          <InfoBotao titulo="Como funciona a comparação">
            <p>Escolha os dois jogos e clique em <b>Comparar</b>.</p>
            <p>Você recebe o <b>placar de vitórias</b> por métrica, a <b>tabela lado a lado</b> (avaliação real, preço, ano, plataformas e gêneros em comum),
              a <b>previsão do modelo</b> para cada um e insights da comparação.</p>
            <p>Cada detalhe abre num pop-up, e o chat responde perguntas sobre os dois jogos.</p>
          </InfoBotao>
        </div>
        <p v-if="aviso" class="aviso">{{ aviso }}</p>

        <div v-if="!gerando && !comparado" class="vazio">
          <ul class="previa">
            <li>Placar de vitórias por métrica</li>
            <li>Tabela lado a lado</li>
            <li>Previsão do modelo para cada um</li>
            <li>Gêneros em comum</li>
            <li>Insights da comparação</li>
            <li>Chat sobre os dois jogos</li>
          </ul>
        </div>

        <ProgressoGeracao v-if="gerando" :etapas="ETAPAS_GERACAO" :progresso="progresso.estado" class="progresso-topo" />

        <div v-if="gerando && !comparado" class="esqueleto">
          <span class="gerando-rotulo">O placar aparece aqui assim que os agentes terminarem...</span>
          <div class="linha-fake alta" /><div class="linha-fake" /><div class="linha-fake media" />
        </div>

        <template v-if="comparado">
          <div class="placar entra">
            <div class="lado" :style="{ '--cor': COR_A }">
              <small>Jogo A</small>
              <strong>{{ comparado.a.nome }}</strong>
              <b>{{ placar.a }}</b>
            </div>
            <div class="meio">
              <small>vitórias por métrica</small>
              <span v-if="vencedor" :style="{ color: vencedor.cor }">{{ vencedor.nome }} vence</span>
              <span v-else>Empate</span>
            </div>
            <div class="lado direita" :style="{ '--cor': COR_B }">
              <small>Jogo B</small>
              <strong>{{ comparado.b.nome }}</strong>
              <b>{{ placar.b }}</b>
            </div>
          </div>

          <div class="subtitulo">Detalhes <small>clique para abrir</small></div>
          <div class="atalhos">
            <AtalhoPopup icone="balanca" titulo="Tabela lado a lado" :texto="`${linhas.length + 1} métricas comparadas`" @abrir="abrir('tabela')" />
            <AtalhoPopup icone="lampada" titulo="Insights" cor="#f5a623" :texto="`${insights.length} pontos sobre a comparação`" :carregando="gerando" @abrir="abrir('insights')" />
          </div>
        </template>
      </div>
    </div>

    <!-- Pop-ups: escolher o jogo A ou B -->
    <JanelaPopup
      v-for="lado in ['a', 'b']" :key="'popup-' + lado"
      :model-value="popup === lado"
      :titulo="`Escolher o jogo ${lado.toUpperCase()}`" :cor="lado === 'a' ? COR_A : COR_B" tamanho="m"
      subtitulo="Busque qualquer jogo do dataset pelo nome"
      @update:model-value="(v) => (popup = v ? lado : null)"
    >
      <div class="escolher">
        <BuscaJogo :model-value="null" :rotulo="`Jogo ${lado.toUpperCase()}`" :cor="lado === 'a' ? COR_A : COR_B" @update:model-value="(j) => escolher(lado, j)" />
        <div class="rapidos">
          <span>Ou escolha um destes:</span>
          <div class="rapidos-grade">
            <button v-for="j in RAPIDOS" :key="j.id" type="button" class="rapido" @click="escolher(lado, j)">
              <CapaJogo :jogo="j" />
              <small>{{ j.nome }}</small>
            </button>
          </div>
        </div>
      </div>
    </JanelaPopup>

    <template v-if="comparado">
      <!-- Pop-up: tabela -->
      <JanelaPopup v-model="popupTabela" titulo="Tabela lado a lado" tamanho="g"
                   :subtitulo="`${comparado.a.nome} × ${comparado.b.nome}`">
        <table>
          <thead>
            <tr><th>Métrica</th><th :style="{ color: COR_A }">A · {{ comparado.a.nome }}</th><th :style="{ color: COR_B }">B · {{ comparado.b.nome }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="l in linhas" :key="l.nome">
              <td class="metrica">{{ l.nome }}<small v-if="l.dica">{{ l.dica }}</small></td>
              <td :class="{ vence: l.melhor === 'a' }" :style="{ '--cor': COR_A }">{{ l.a }}</td>
              <td :class="{ vence: l.melhor === 'b' }" :style="{ '--cor': COR_B }">{{ l.b }}</td>
            </tr>
            <tr>
              <td class="metrica">Gêneros<small>destacados = em comum</small></td>
              <td><div class="generos"><GeneroTag v-for="g in comparado.a.generos" :key="g" :genero="g" :class="{ comum: comparado.b.generos.includes(g) }" /></div></td>
              <td><div class="generos"><GeneroTag v-for="g in comparado.b.generos" :key="g" :genero="g" :class="{ comum: comparado.a.generos.includes(g) }" /></div></td>
            </tr>
          </tbody>
        </table>
        <p class="nota">
          A previsão do modelo usa só o perfil (gêneros, preço, plataformas, ano). Idade, conquistas e multiplayer
          não estão na ficha e entram como valores neutros.
        </p>
      </JanelaPopup>

      <!-- Pop-up: insights -->
      <JanelaPopup v-model="popupInsights" titulo="Insights da comparação" cor="#f5a623" tamanho="m"
                   subtitulo="A comparação explicada em linguagem simples">
        <InsightsLista :itens="insights" />
      </JanelaPopup>

      <!-- Pop-up: chat -->
      <JanelaPopup ref="janelaChat" v-model="popupChat" titulo="Pergunte sobre a comparação" minimizavel cor="#a4d007" tamanho="g"
                   subtitulo="Os agentes recebem as métricas dos dois jogos junto com a pergunta">
        <ChatPainel
          v-if="!gerando"
          titulo="Chat com os agentes"
          :boas-vindas="`Comparei ${comparado.a.nome} e ${comparado.b.nome}. O que você quer saber?`"
          :sugestoes="sugestoesChat"
          :contexto="contexto"
          altura="360px"
          class="sem-moldura"
        />
      </JanelaPopup>
    </template>
  </section>
</template>

<style scoped>
.layout { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }
.bloco { padding: 1.2rem; scroll-margin-top: 130px; }

/* Escolha */
.duelo { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); align-items: stretch; gap: 0.7rem; }
.vaga {
  display: flex; flex-direction: column; align-items: center; gap: 0.35rem; padding: 0.7rem; cursor: pointer; text-align: center; min-width: 0;
  color: var(--texto); background: rgba(0, 0, 0, 0.3); border: 1px solid var(--cor); border-radius: 5px;
  transition: transform 0.15s, box-shadow 0.15s; animation: entrar 0.35s ease-out both;
}
.vaga:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45), 0 0 16px color-mix(in srgb, var(--cor) 30%, transparent); }
.vaga:disabled { cursor: default; }
.vaga.vazia { border-style: dashed; justify-content: center; min-height: 190px; background: color-mix(in srgb, var(--cor) 5%, rgba(0, 0, 0, 0.3)); }
.lado-rotulo { align-self: flex-start; font-size: 0.68rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.12em; color: var(--cor); }
.vaga :deep(.capa) { width: 100%; border-radius: 3px; }
.vaga strong { color: #fff; font-weight: 600; font-size: 0.92rem; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.vaga small { font-size: 0.72rem; color: var(--texto-fraco); }
.mais {
  display: grid; place-items: center; width: 48px; height: 48px; border-radius: 50%; font-size: 1.6rem; line-height: 1;
  color: var(--cor); border: 2px dashed var(--cor);
}
.trocar { margin-top: 0.2rem; font-size: 0.7rem; color: var(--cor); text-transform: uppercase; letter-spacing: 0.08em; }
.versus { order: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.5rem; }
.versus span { font-weight: 700; font-size: 1rem; color: var(--texto-fraco); letter-spacing: 0.12em; }
.inverter { width: 30px; height: 30px; border-radius: 50%; background: rgba(0, 0, 0, 0.3); border: 1px solid #3d4f63; color: var(--texto-fraco); cursor: pointer; font-size: 0.9rem; }
.inverter:hover:not(:disabled) { border-color: var(--destaque); color: var(--destaque); }
.botoes { display: flex; gap: 0.7rem; margin-top: 1.1rem; }
.grande { flex: 1; display: flex; justify-content: center; align-items: center; gap: 0.5rem; padding: 0.8rem; font-size: 1rem; }
.spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }
.aviso { margin: 0.8rem 0 0; padding: 0.55rem 0.8rem; font-size: 0.85rem; background: rgba(245, 166, 35, 0.1); border-left: 3px solid var(--laranja); border-radius: 2px; }
.resultado .aviso { margin: 0 0 0.9rem; }

/* Pop-up de escolha */
.escolher { display: flex; flex-direction: column; gap: 1.2rem; min-height: 300px; }
.rapidos > span { display: block; margin-bottom: 0.5rem; font-size: 0.75rem; color: var(--texto-fraco); }
.rapidos-grade { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.5rem; }
.rapido {
  display: flex; flex-direction: column; gap: 0.3rem; padding: 0; overflow: hidden; cursor: pointer; text-align: left;
  background: rgba(0, 0, 0, 0.3); border: 1px solid var(--borda); border-radius: 4px; color: var(--texto); transition: all 0.15s;
}
.rapido:hover { border-color: var(--destaque); transform: translateY(-2px); }
.rapido small { padding: 0 0.45rem 0.4rem; font-size: 0.72rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Resultado */
.vazio { color: var(--texto-fraco); font-size: 0.88rem; }
.vazio > p { margin: 0 0 0.7rem; }
.vazio b { color: var(--texto); }
.progresso-topo { margin-bottom: 1.1rem; }
.resultado .esqueleto { padding: 0.4rem 0 0; }
.subtitulo { display: flex; align-items: baseline; gap: 0.5rem; margin: 0 0 0.6rem; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--texto-fraco); }
.subtitulo small { font-size: 0.66rem; text-transform: none; letter-spacing: 0; opacity: 0.8; }

.placar { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 0.6rem; margin-bottom: 1.1rem; padding: 0.9rem; background: rgba(0, 0, 0, 0.3); border-radius: 3px; }
.lado { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; border-left: 3px solid var(--cor); padding-left: 0.6rem; }
.lado.direita { text-align: right; border-left: none; border-right: 3px solid var(--cor); padding: 0 0.6rem 0 0; }
.lado small { font-size: 0.65rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--cor); }
.lado strong { color: #fff; font-weight: 600; font-size: 0.9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.lado b { font-size: 2rem; line-height: 1.1; color: var(--cor); }
.meio { display: flex; flex-direction: column; align-items: center; gap: 0.2rem; text-align: center; }
.meio small { color: var(--texto-fraco); font-size: 0.62rem; text-transform: uppercase; letter-spacing: 0.1em; }
.meio span { font-size: 0.8rem; font-weight: 600; color: var(--texto); }

/* Tabela (no pop-up) */
table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
th { text-align: left; font-size: 0.72rem; letter-spacing: 0.06em; padding: 0.4rem 0.5rem; border-bottom: 1px solid var(--borda); }
td { padding: 0.55rem 0.5rem; border-bottom: 1px solid rgba(42, 63, 85, 0.5); vertical-align: middle; }
td.metrica { color: var(--texto-fraco); white-space: nowrap; }
td.metrica small { display: block; font-size: 0.66rem; opacity: 0.75; }
td.vence { color: var(--cor); font-weight: 600; background: color-mix(in srgb, var(--cor) 8%, transparent); }
.generos { display: flex; flex-wrap: wrap; gap: 0.25rem; }
.generos .tag:not(.comum) { opacity: 0.55; }
.nota { margin: 0.9rem 0 0; font-size: 0.72rem; color: var(--texto-fraco); line-height: 1.4; }

.cartao.sem-moldura { background: none; border: none; box-shadow: none; padding: 0; }

@keyframes gira { to { transform: rotate(360deg); } }

@media (max-width: 900px) {
  .layout { grid-template-columns: 1fr; }
}
@media (max-width: 520px) {
  .rapidos-grade { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .placar { grid-template-columns: 1fr 1fr; }
  .meio { grid-column: 1 / -1; order: 3; }
  td.metrica { white-space: normal; }
}
</style>
