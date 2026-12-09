<script setup>
import { computed, ref, watch } from 'vue'
import BuscaJogo from '@/componentes/BuscaJogo.vue'
import ChatPainel from '@/componentes/ChatPainel.vue'
import GeneroTag from '@/componentes/GeneroTag.vue'
import Icone from '@/componentes/Icone.vue'
import InsightsLista from '@/componentes/InsightsLista.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import { preverAvaliacao } from '@/servicos/api'
import { GENEROS, JOGOS_DEMO } from '@/servicos/dadosDemo'
import { contextoComparacao, insightsComparacao, linhasComparacao, respostaDemoComparacao } from '@/servicos/insights'
import { estado, executarTarefaDemo, reproduzirPassosDaApi } from '@/servicos/orquestrador'

const COR_A = '#66c0f4'
const COR_B = '#ff8f4d'

const jogoA = ref(null)
const jogoB = ref(null)
const comparado = ref(null) // { a, b, prevA, prevB, modo }
const aviso = ref('')
const aguardandoApi = ref(false)

// Trocar um dos jogos apaga a comparação anterior.
watch([jogoA, jogoB], () => { comparado.value = null })

function exemplo() {
  jogoA.value = JOGOS_DEMO.find((j) => j.nome === 'Hades')
  jogoB.value = JOGOS_DEMO.find((j) => j.nome === 'Hollow Knight')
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
  const a = jogoA.value
  const b = jogoB.value
  aviso.value = ''
  comparado.value = null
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

  try {
    aguardandoApi.value = true
    const [prevA, prevB] = await Promise.all([preverAvaliacao(corpoDoJogo(a)), preverAvaliacao(corpoDoJogo(b))])
      .finally(() => { aguardandoApi.value = false })
    const soModelo = (r) => r.passos.filter((p) => p.agente === 'agente_modelo' && p.tipo === 'ferramenta' && p.ferramenta === 'prever_bem_avaliado')
    await reproduzirPassosDaApi(titulo, [
      ...inicio,
      ...soModelo(prevA).map(rotuloModelo(a, 'A ·')),
      ...soModelo(prevB).map(rotuloModelo(b, 'B ·')),
      ...fim,
    ])
    comparado.value = { a, b, prevA, prevB, modo: 'api' }
  } catch (erro) {
    if (comparado.value) return
    aviso.value = `API indisponível (${erro.message}). A previsão do modelo abaixo é uma simulação.`
    const prevA = previsaoLocal(a)
    const prevB = previsaoLocal(b)
    await executarTarefaDemo(titulo, [
      ...inicio.map((e) => [350, e]),
      [500, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever_bem_avaliado', detalhe: `A · ${a.nome}: ${Math.round(prevA.probabilidade * 100)}% (simulação)` }],
      [500, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever_bem_avaliado', detalhe: `B · ${b.nome}: ${Math.round(prevB.probabilidade * 100)}% (simulação)` }],
      ...fim.map((e) => [250, e]),
    ])
    comparado.value = { a, b, prevA, prevB, modo: 'demo' }
  }
}

const linhas = computed(() => (comparado.value ? linhasComparacao(comparado.value.a, comparado.value.b, comparado.value.prevA, comparado.value.prevB) : []))
const placar = computed(() => ({
  a: linhas.value.filter((l) => l.melhor === 'a').length,
  b: linhas.value.filter((l) => l.melhor === 'b').length,
}))
const insights = computed(() => (comparado.value ? insightsComparacao(comparado.value.a, comparado.value.b, comparado.value.prevA, comparado.value.prevB) : []))
const contexto = computed(() => (comparado.value ? contextoComparacao(comparado.value.a, comparado.value.b, comparado.value.prevA, comparado.value.prevB) : ''))
const respostaDemo = computed(() => (comparado.value ? respostaDemoComparacao(comparado.value.a, comparado.value.b, comparado.value.prevA, comparado.value.prevB) : null))
const sugestoesChat = computed(() => (comparado.value
  ? [`Qual dos dois vale mais a pena?`, 'Por que o modelo errou (ou acertou)?', 'O que eles têm em comum?', `Jogos parecidos com ${comparado.value.a.nome}?`]
  : []))
</script>

<template>
  <section>
    <nav class="trilha"><RouterLink to="/ferramentas"><Icone nome="maleta" :tamanho="13" /> Ferramentas</RouterLink> <Icone nome="seta-dir" :tamanho="12" /> Comparar dois jogos</nav>
    <h1 class="titulo">
      <Icone nome="balanca" :tamanho="26" /> Comparar dois jogos
      <span v-if="comparado?.modo === 'demo'" class="selo-demo">DEMO</span>
    </h1>
    <p class="sub">
      Escolha dois jogos e veja, lado a lado, <b>avaliação real</b>, <b>preço</b>, <b>ano</b>, <b>plataformas</b> e <b>gêneros</b>,
      além da <b>previsão do modelo</b> para o perfil de cada um. No fim, os insights explicam as diferenças e você pode perguntar no chat.
    </p>

    <div class="layout">
      <div class="coluna">
        <div class="cartao escolha">
          <div class="titulo-secao"><Icone nome="controle" :tamanho="14" /> Escolha os jogos</div>
          <div class="duelo">
            <BuscaJogo v-model="jogoA" rotulo="Jogo A" :cor="COR_A" />
            <span class="versus">VS</span>
            <BuscaJogo v-model="jogoB" rotulo="Jogo B" :cor="COR_B" />
          </div>
          <div class="botoes">
            <button class="btn btn-verde grande" :disabled="!jogoA || !jogoB || estado.rodando || aguardandoApi || jogoA.id === jogoB.id" @click="comparar">
              <Icone :nome="estado.rodando ? 'chip' : 'balanca'" :tamanho="16" />
              {{ estado.rodando || aguardandoApi ? 'Comparando...' : 'Comparar' }}
            </button>
            <button v-if="!jogoA && !jogoB" type="button" class="btn btn-escuro" @click="exemplo">Usar exemplo</button>
          </div>
          <p v-if="jogoA && jogoB && jogoA.id === jogoB.id" class="aviso"><Icone nome="info" :tamanho="14" /> Escolha dois jogos diferentes.</p>
          <p v-if="aguardandoApi" class="aviso"><Icone nome="info" :tamanho="14" /> Consultando a API... se ela estava dormindo (plano gratuito do Render), pode levar até ~50 s.</p>
          <p v-if="aviso" class="aviso"><Icone nome="info" :tamanho="14" /> {{ aviso }}</p>
        </div>

        <div v-if="comparado" class="cartao resultado">
          <div class="titulo-secao"><Icone nome="ordenar" :tamanho="14" /> Métricas lado a lado</div>
          <div class="placar">
            <span :style="{ color: COR_A }">{{ comparado.a.nome }} <b>{{ placar.a }}</b></span>
            <small>vitórias por métrica</small>
            <span :style="{ color: COR_B }"><b>{{ placar.b }}</b> {{ comparado.b.nome }}</span>
          </div>
          <table>
            <thead>
              <tr><th>Métrica</th><th :style="{ color: COR_A }">A</th><th :style="{ color: COR_B }">B</th></tr>
            </thead>
            <tbody>
              <tr v-for="l in linhas" :key="l.nome">
                <td class="metrica"><Icone :nome="l.icone" :tamanho="14" /> {{ l.nome }}<small v-if="l.dica">{{ l.dica }}</small></td>
                <td :class="{ vence: l.melhor === 'a' }" :style="{ '--cor': COR_A }">{{ l.a }} <Icone v-if="l.melhor === 'a'" nome="trofeu" :tamanho="13" /></td>
                <td :class="{ vence: l.melhor === 'b' }" :style="{ '--cor': COR_B }">{{ l.b }} <Icone v-if="l.melhor === 'b'" nome="trofeu" :tamanho="13" /></td>
              </tr>
              <tr>
                <td class="metrica"><Icone nome="etiqueta" :tamanho="14" /> Gêneros</td>
                <td><div class="generos"><GeneroTag v-for="g in comparado.a.generos" :key="g" :genero="g" :class="{ comum: comparado.b.generos.includes(g) }" /></div></td>
                <td><div class="generos"><GeneroTag v-for="g in comparado.b.generos" :key="g" :genero="g" :class="{ comum: comparado.a.generos.includes(g) }" /></div></td>
              </tr>
            </tbody>
          </table>
          <p class="nota">
            <Icone nome="info" :tamanho="13" />
            A previsão do modelo usa só o perfil (gêneros, preço, plataformas, ano). Idade, conquistas e multiplayer não estão na ficha e entram como valores neutros.
            Gêneros destacados são os que os dois têm em comum.
          </p>
        </div>
      </div>

      <OrquestradorPainel />
    </div>

    <div v-if="comparado" class="insights-area">
      <div class="cartao bloco">
        <div class="titulo-secao"><Icone nome="lampada" :tamanho="14" /> Insights da comparação</div>
        <InsightsLista :itens="insights" />
      </div>
      <ChatPainel
        titulo="Pergunte sobre a comparação"
        descricao="Os agentes recebem as métricas dos dois jogos junto com a pergunta."
        :boas-vindas="`Comparei ${comparado.a.nome} e ${comparado.b.nome}. O que você quer saber?`"
        :sugestoes="sugestoesChat"
        :contexto="contexto"
        :resposta-demo="respostaDemo"
        altura="340px"
      />
    </div>
  </section>
</template>

<style scoped>
.trilha { display: flex; align-items: center; gap: 0.35rem; font-size: 0.8rem; color: var(--texto-fraco); margin-bottom: 0.5rem; }
.trilha a { display: inline-flex; align-items: center; gap: 0.3rem; color: var(--destaque); text-decoration: none; }
.trilha a:hover { text-decoration: underline; }
.titulo { display: flex; align-items: center; gap: 0.6rem; }
.titulo .icone { color: var(--destaque); }
.sub { color: var(--texto-fraco); line-height: 1.5; max-width: 820px; margin: 0.4rem 0 1.2rem; }
.sub b { color: var(--texto); }
.layout, .insights-area { display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }
.insights-area { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); margin-top: 1.5rem; }
.coluna { display: flex; flex-direction: column; gap: 1.2rem; min-width: 0; }
.escolha, .resultado, .bloco { padding: 1.2rem; }
.duelo { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); gap: 1rem; align-items: start; }
.versus { align-self: center; font-weight: 700; font-size: 1.1rem; color: var(--texto-fraco); letter-spacing: 0.1em; }
.botoes { display: flex; gap: 0.7rem; margin-top: 1rem; }
.grande { flex: 1; display: flex; justify-content: center; align-items: center; gap: 0.5rem; padding: 0.8rem; font-size: 1rem; }
.aviso { display: flex; align-items: center; gap: 0.5rem; margin: 0.8rem 0 0; padding: 0.55rem 0.8rem; font-size: 0.85rem; background: rgba(245, 166, 35, 0.1); border-left: 3px solid var(--laranja); border-radius: 2px; }

.placar { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.8rem; font-size: 0.9rem; }
.placar b { font-size: 1.5rem; margin: 0 0.3rem; }
.placar small { color: var(--texto-fraco); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.1em; }
table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
th { text-align: left; font-size: 0.72rem; letter-spacing: 0.1em; padding: 0.3rem 0.5rem; border-bottom: 1px solid var(--borda); }
td { padding: 0.5rem; border-bottom: 1px solid rgba(42, 63, 85, 0.5); vertical-align: middle; }
td.metrica { color: var(--texto-fraco); white-space: nowrap; }
td.metrica .icone { margin-right: 0.3rem; }
td.metrica small { display: block; font-size: 0.66rem; opacity: 0.75; margin-left: 1.4rem; }
td.vence { color: var(--cor); font-weight: 600; background: color-mix(in srgb, var(--cor) 8%, transparent); }
.generos { display: flex; flex-wrap: wrap; gap: 0.25rem; }
.generos .tag:not(.comum) { opacity: 0.55; }
.nota { display: flex; gap: 0.4rem; margin: 0.9rem 0 0; font-size: 0.72rem; color: var(--texto-fraco); line-height: 1.4; }
.nota .icone { margin-top: 2px; }

@media (max-width: 900px) { .layout, .insights-area { grid-template-columns: 1fr; } }
@media (max-width: 560px) { .duelo { grid-template-columns: 1fr; } }
</style>
