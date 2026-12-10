<script setup>
import { computed, nextTick, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import AnalisePreco from '@/componentes/AnalisePreco.vue'
import AtalhoPopup from '@/componentes/AtalhoPopup.vue'
import BotaoOrquestrador from '@/componentes/BotaoOrquestrador.vue'
import CabecalhoFerramenta from '@/componentes/CabecalhoFerramenta.vue'
import ChatPainel from '@/componentes/ChatPainel.vue'
import Icone from '@/componentes/Icone.vue'
import InfoBotao from '@/componentes/InfoBotao.vue'
import InsightsLista from '@/componentes/InsightsLista.vue'
import JanelaPopup from '@/componentes/JanelaPopup.vue'
import ProgressoGeracao from '@/componentes/ProgressoGeracao.vue'
import { preverAvaliacao } from '@/servicos/api'
import { PLATAFORMAS as INFO_PLATAFORMAS } from '@/servicos/catalogo'
import { GENEROS } from '@/servicos/dadosDemo'
import { EXPLICA_FATOR, contextoPrevisao, insightsPrevisao, simularCenarios } from '@/servicos/insights'
import { analisarPreco, contextoPreco } from '@/servicos/precos'
import { AGENTES, estado, executarTarefaDemo, reproduzirPassosDaApi } from '@/servicos/orquestrador'
import { criarProgresso, esperar, rolarSeEscondido } from '@/servicos/progresso'

// Pop-up aberto: 'jogo' (formulário) | 'fatores' | 'preco' | 'insights' | 'cenarios' | null
const popup = ref(null)
const abrir = (nome) => { popup.value = nome }
const aberto = (nome) => computed({
  get: () => popup.value === nome,
  set: (v) => { popup.value = v ? nome : null },
})
const popupJogo = aberto('jogo')
const popupFatores = aberto('fatores')
const popupPreco = aberto('preco')
const popupInsights = aberto('insights')
const popupCenarios = aberto('cenarios')
// O chat é independente dos outros pop-ups: pode ficar minimizado enquanto eles abrem.
const popupChat = ref(false)
const janelaChat = ref(null)
const abrirChat = () => { popupChat.value = true; janelaChat.value?.restaurar() }

// Etapas da página (barra numerada do cabeçalho): cada uma abre o pop-up ou rola até o card.
const ETAPAS_PAGINA = [
  { texto: 'Descreva o jogo', acao: () => abrir('jogo') },
  { texto: 'Gere a previsão', alvo: 'etapa-resultado' },
  { texto: 'Veja a análise', alvo: 'etapa-resultado' },
  { texto: 'Pergunte no chat', acao: () => abrirChat() },
]

// Etapas reais da geração (mostradas no painel de resultado enquanto rodam).
const ETAPAS_GERACAO = [
  { id: 'api', texto: 'Enviando seu jogo para a API', dica: 'Se o servidor estava dormindo (plano gratuito), a primeira resposta pode levar até ~50 s.' },
  { id: 'modelo', texto: `${AGENTES.agente_modelo.nome} calculando a chance no modelo de ML` },
  { id: 'preco', texto: 'Comparando seu preço com os lançamentos recentes' },
  { id: 'cenarios', texto: 'Testando cenários "e se...?" no modelo' },
  { id: 'insights', texto: 'Montando os insights' },
]

const entrada = reactive({
  nome: '',
  generos: ['RPG', 'Indie'],
  plataformas: ['win'],
  preco: 14.99,
  ano: 2025,
  idadeMinima: 0,
  conquistas: 30,
  multiplayer: false,
})
const resultado = ref(null)
const modo = ref(null) // 'api' | 'demo'
const aviso = ref('')
const cenarios = ref([])
const analisePreco = ref(null)
const aguardandoApi = ref(false) // a API do Render pode levar ~50 s para acordar
const carregandoPreco = ref(false)
const carregandoCenarios = ref(false)
const corpoUsado = ref(null) // o que foi enviado na última previsão (para insights e chat)
const nomeUsado = ref('')
const progresso = criarProgresso()
const painelResultado = ref(null)
const destacar = ref(false) // selo "NOVO" nos cards recém-gerados
let timerDestaque

// Preenchimento vindo da ficha de um jogo em "Explorar jogos" (?nome=&generos=&plataformas=&ano=&preco=)
const route = useRoute()
const origem = ref(null)
if (route.query.generos) {
  const q = route.query
  entrada.nome = q.nome ?? ''
  entrada.generos = String(q.generos).split(',').filter((g) => GENEROS.includes(g))
  entrada.plataformas = q.plataformas ? String(q.plataformas).split(',') : ['win']
  if (q.ano) entrada.ano = Number(q.ano)
  if (q.preco !== undefined) entrada.preco = Number(q.preco)
  origem.value = entrada.nome
}

const PLATAFORMAS = Object.entries(INFO_PLATAFORMAS).map(([id, p]) => ({ id, ...p }))

// O modelo trabalha em dólar (US$), a mesma moeda do dataset.
// O campo guarda o texto digitado do jeito que está (aceita vírgula ou ponto) e só o reformata
// ao sair dele, para não "pular" o valor enquanto a pessoa digita.
const PRECO_MAX = 1000
const precoTexto = ref('')

function formatarCampoPreco() {
  precoTexto.value = entrada.preco.toFixed(2)
}

function lerPreco(texto) {
  let t = String(texto).replace(/[^\d.,]/g, '')
  // "1.234,56" (padrão BR): o ponto é separador de milhar; senão a vírgula vale como decimal.
  if (t.includes(',')) t = t.replace(/\./g, '').replace(',', '.')
  const n = parseFloat(t)
  return Number.isFinite(n) ? n : null
}

function digitarPreco(evento) {
  precoTexto.value = evento.target.value
  const n = lerPreco(evento.target.value)
  if (n === null) return
  entrada.preco = Math.min(n, PRECO_MAX)
}

function sairDoPreco() {
  if (lerPreco(precoTexto.value) === null) entrada.preco = 0
  entrada.preco = Math.round(entrada.preco * 100) / 100
  formatarCampoPreco()
}

formatarCampoPreco()

function alternar(lista, valor) {
  const i = lista.indexOf(valor)
  i >= 0 ? lista.splice(i, 1) : lista.push(valor)
}

const corpoDaRequisicao = () => ({
  generos: entrada.generos,
  plataformas: entrada.plataformas,
  preco: Number(entrada.preco) || 0,
  ano: entrada.ano,
  idade_minima: entrada.idadeMinima,
  conquistas: entrada.conquistas,
  multiplayer: entrada.multiplayer,
})

// Só para quando a API estiver fora do ar: números ilustrativos, não vêm do modelo.
function previsaoDemo(e) {
  const peso = { RPG: 3, Estratégia: 1, Ação: -2, Aventura: 2, Simulação: -1, Indie: 2, Casual: -1, Esporte: -6, Corrida: -3, 'Free to Play': -10, MMO: -12, 'Early Access': -5, Terror: 0, Puzzle: 4 }
  const fatores = [
    { nome: 'Gêneros', valor: e.generos.reduce((s, g) => s + (peso[g] ?? 0), 0) },
    { nome: 'Preço', valor: e.preco === 0 ? -6 : e.preco > 40 ? -3 : 2 },
    { nome: 'Plataformas', valor: (e.plataformas.length - 1) * 3 },
    { nome: 'Conquistas', valor: e.conquistas > 0 ? 2 : -2 },
    { nome: 'Multiplayer', valor: e.multiplayer ? -4 : 0 },
    { nome: 'Classificação etária', valor: e.idade_minima >= 17 ? -1 : 0 },
    { nome: 'Ano de lançamento', valor: (e.ano - 2018) * 1.2 },
  ].sort((a, b) => Math.abs(b.valor) - Math.abs(a.valor))
  const prob = Math.min(0.95, Math.max(0.05, 0.6 + fatores.reduce((s, f) => s + f.valor, 0) / 100))
  return { probabilidade: prob, bem_avaliado: prob >= 0.5, definicao: '>= 80% de avaliações positivas', fatores, modelo: { nome: 'simulação local' } }
}

async function prever() {
  if (!podeEnviar.value || enviando.value) return
  popup.value = null
  popupChat.value = false
  resultado.value = null
  cenarios.value = []
  analisePreco.value = null
  aviso.value = ''
  destacar.value = false
  const corpo = corpoDaRequisicao()
  corpoUsado.value = corpo
  nomeUsado.value = entrada.nome
  const titulo = `Prever avaliação: ${entrada.nome || 'jogo sem nome'}`

  progresso.iniciar('api')
  await nextTick()
  rolarSeEscondido(painelResultado.value)

  let r
  let preditor = preverAvaliacao
  try {
    aguardandoApi.value = true
    r = await preverAvaliacao(corpo).finally(() => { aguardandoApi.value = false })
    modo.value = 'api'
    progresso.marcar('modelo')
    await reproduzirPassosDaApi(titulo, r.passos)
  } catch (erro) {
    modo.value = 'demo'
    aviso.value = `API indisponível (${erro.message}). Mostrando uma simulação.`
    r = previsaoDemo(corpo)
    preditor = async (c) => previsaoDemo(c)
    progresso.marcar('modelo')
    await executarTarefaDemo(titulo, [
      [150, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Requisição da página de previsão' }],
      [350, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_modelo', detalhe: 'Pedido de previsão' }],
      [250, { tipo: 'agente_inicio', agente: 'agente_modelo', detalhe: 'Simulação local (API offline)' }],
      [600, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'preparar_features', detalhe: `${corpo.generos.length} gêneros · ${corpo.plataformas.length} plataformas` }],
      [700, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever_bem_avaliado', detalhe: `${Math.round(r.probabilidade * 100)}% de chance` }],
      [300, { tipo: 'agente_fim', agente: 'agente_modelo', detalhe: 'Previsão pronta' }],
      [200, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Resultado enviado para a tela' }],
    ])
  }
  resultado.value = r
  await gerarAnalise(corpo, r, preditor)
}

// Depois da chance: análise de preço e simulações "e se...?". Rodam ao mesmo tempo;
// a tela mostra uma etapa por vez, e cada card substitui o seu esqueleto quando fica pronto.
async function gerarAnalise(corpo, r, preditor) {
  carregandoPreco.value = true
  carregandoCenarios.value = true
  const precoPromessa = analisarPreco(corpo).catch(() => null)
  const cenariosPromessa = simularCenarios(corpo, r.probabilidade, preditor).catch(() => [])

  progresso.marcar('preco')
  analisePreco.value = await precoPromessa
  carregandoPreco.value = false

  progresso.marcar('cenarios')
  cenarios.value = await cenariosPromessa
  carregandoCenarios.value = false

  progresso.marcar('insights')
  await esperar(300)
  progresso.concluir()

  destacar.value = true
  clearTimeout(timerDestaque)
  timerDestaque = setTimeout(() => { destacar.value = false }, 6000)
}

const CAMPOS = { idade_minima: 'idadeMinima' }
function aplicarCenario(c) {
  for (const [campo, valor] of Object.entries(c.mudanca)) entrada[CAMPOS[campo] ?? campo] = Array.isArray(valor) ? [...valor] : valor
  formatarCampoPreco() // um cenário pode mudar o preço (ex.: deixar gratuito)
  prever()
}

const insights = computed(() => (resultado.value ? insightsPrevisao(resultado.value, cenarios.value) : []))
const contexto = computed(() => (resultado.value && corpoUsado.value
  ? [contextoPrevisao(nomeUsado.value, corpoUsado.value, resultado.value, cenarios.value), contextoPreco(analisePreco.value)].filter(Boolean).join('\n')
  : ''))
const sugestoesChat = [
  'O que eu mudo para aumentar a chance?',
  'Por que o resultado deu isso?',
  'Meu preço está bom para o gênero?',
  'Que jogos parecidos fizeram sucesso?',
]
const maiorDelta = () => Math.max(...cenarios.value.map((c) => Math.abs(c.delta)), 1)

const pct = computed(() => (resultado.value ? Math.round(resultado.value.probabilidade * 100) : 0))
const veredito = computed(() => {
  const p = pct.value
  if (p >= 70) return { texto: 'Boa chance de ser bem avaliado', cor: 'var(--verde)' }
  if (p >= 50) return { texto: 'Chance moderada', cor: 'var(--destaque)' }
  return { texto: 'Chance baixa', cor: 'var(--vermelho)' }
})
const maiorFator = () => Math.max(...resultado.value.fatores.map((f) => Math.abs(f.valor)), 1)
const roc = computed(() => resultado.value?.modelo?.validacao?.roc_auc)

const gerando = computed(() => progresso.estado.ativo)
const etapaAtual = computed(() => {
  if (!gerando.value && !resultado.value) return 0
  if (gerando.value) return resultado.value ? 2 : 1
  return 3
})
const enviando = computed(() => estado.rodando || aguardandoApi.value || gerando.value)
const podeEnviar = computed(() => entrada.generos.length > 0 && entrada.plataformas.length > 0)

// Textos curtos dos cartões que abrem os pop-ups.
const fatorPrincipal = computed(() => {
  const f = resultado.value?.fatores?.reduce((a, b) => (Math.abs(b.valor) > Math.abs(a.valor) ? b : a), resultado.value.fatores[0])
  return f ? `${f.nome} pesou mais (${f.valor >= 0 ? '+' : ''}${f.valor.toFixed(1)})` : ''
})
const melhorCenario = computed(() => {
  const c = [...cenarios.value].sort((a, b) => b.delta - a.delta)[0]
  return c ? `Melhor: ${c.nome} (${c.delta >= 0 ? '+' : ''}${c.delta.toFixed(1)})` : 'Nenhuma simulação'
})
const nomesPlataformas = computed(() => entrada.plataformas.map((id) => INFO_PLATAFORMAS[id]?.nome ?? id).join(', ') || 'nenhuma')
const IDADES = { 0: 'Livre', 10: '10+', 13: '13+', 17: '17+', 18: '18+' }
</script>

<template>
  <section>
    <CabecalhoFerramenta titulo="Previsão de avaliação" :etapas="ETAPAS_PAGINA" :atual="etapaAtual" :gerando="gerando" />

    <div class="barra-acoes">
      <BotaoOrquestrador />
      <button type="button" class="botao-pilula" :disabled="!resultado || gerando" @click="abrirChat()">
        <Icone nome="chat" :tamanho="16" />
        <span class="nome">Chat</span>
        <small>{{ resultado && !gerando ? 'pergunte sobre o resultado' : 'abre após a previsão' }}</small>
      </button>
    </div>

    <p v-if="origem" class="origem">
      Formulário preenchido a partir de <b>{{ origem }}</b>. Ajuste o que quiser e clique em Prever avaliação.
    </p>

    <div class="layout">
      <!-- 1. Resumo do jogo (o formulário fica no pop-up) -->
      <div id="etapa-entrada" class="cartao bloco jogo">
        <div class="titulo-secao">
          <span class="num-etapa">1</span> Seu jogo
          <button type="button" class="editar" :disabled="enviando" @click="abrir('jogo')">
            <Icone nome="etiqueta" :tamanho="13" /> Editar
          </button>
        </div>

        <button type="button" class="ficha" :disabled="enviando" title="Clique para editar" @click="abrir('jogo')">
          <strong class="nome-jogo">{{ entrada.nome || 'Jogo sem nome' }}</strong>
          <div class="tags-jogo">
            <span v-for="g in entrada.generos" :key="g" class="tag">{{ g }}</span>
            <span v-if="!entrada.generos.length" class="tag falta-tag">sem gênero</span>
          </div>
          <dl>
            <div><dt>Preço</dt><dd>{{ entrada.preco === 0 ? 'Gratuito' : `US$ ${entrada.preco.toFixed(2)}` }}</dd></div>
            <div><dt>Ano</dt><dd>{{ entrada.ano }}</dd></div>
            <div><dt>Plataformas</dt><dd>{{ nomesPlataformas }}</dd></div>
            <div><dt>Idade</dt><dd>{{ IDADES[entrada.idadeMinima] ?? entrada.idadeMinima }}</dd></div>
            <div><dt>Conquistas</dt><dd>{{ entrada.conquistas }}</dd></div>
            <div><dt>Multiplayer</dt><dd>{{ entrada.multiplayer ? 'Sim' : 'Não' }}</dd></div>
          </dl>
        </button>

        <p v-if="!podeEnviar" class="falta">Escolha pelo menos um gênero e uma plataforma em <b>Editar</b>.</p>
        <button type="button" class="btn btn-verde grande" :disabled="enviando || !podeEnviar" @click="prever">
          <span v-if="enviando" class="spinner" />
          {{ enviando ? 'Gerando previsão...' : resultado ? 'Prever de novo' : 'Prever avaliação' }}
        </button>
      </div>

      <!-- 2. Resultado: a chance fica aqui; cada análise abre no seu pop-up -->
      <div id="etapa-resultado" ref="painelResultado" class="cartao bloco resultado" :class="{ novo: destacar }">
        <div class="titulo-secao"><span class="num-etapa">2</span> Resultado
          <InfoBotao titulo="Como funciona a previsão">
            <p>Confira os dados do seu jogo e clique em <b>Prever avaliação</b>.</p>
            <p>Você recebe a <b>chance de ele ser bem avaliado</b> na Steam (80% ou mais de avaliações positivas), o que mais pesou,
              se o <b>preço</b> está alinhado com os lançamentos recentes do gênero, insights e simulações do que mudar para melhorar.</p>
            <p>Cada análise abre num pop-up, e o chat responde perguntas sobre o resultado.</p>
          </InfoBotao>
        </div>

        <p v-if="aviso" class="aviso">{{ aviso }}</p>

        <div v-if="!gerando && !resultado" class="vazio">
          <ul class="previa">
            <li>Chance de ser bem avaliado</li>
            <li>O que mais pesou</li>
            <li>Seu preço x mercado</li>
            <li>Insights</li>
            <li>Simulações "e se...?"</li>
            <li>Chat sobre o resultado</li>
          </ul>
        </div>

        <ProgressoGeracao v-if="gerando" :etapas="ETAPAS_GERACAO" :progresso="progresso.estado" class="progresso-topo" />

        <div v-if="gerando && !resultado" class="esqueleto">
          <span class="gerando-rotulo">A chance aparece aqui assim que o modelo responder...</span>
          <div class="linha-fake alta" /><div class="linha-fake media" /><div class="linha-fake" />
        </div>

        <template v-if="resultado">
          <div class="destaque entra" :style="{ borderLeftColor: veredito.cor }">
            <span class="rotulo">Chance de ser bem avaliado</span>
            <span class="valor" :style="{ color: veredito.cor }">{{ pct }}%</span>
            <span class="veredito" :style="{ color: veredito.cor }">{{ veredito.texto }}</span>
            <div class="medidor"><i :style="{ width: pct + '%', background: veredito.cor }" /></div>
            <span class="faixa">"Bem avaliado" = {{ resultado.definicao }}</span>
          </div>

          <div class="subtitulo">Análise do resultado <small>clique para abrir</small></div>
          <div class="atalhos">
            <AtalhoPopup icone="grafico" titulo="O que mais pesou" :texto="fatorPrincipal" cor="#b77cf2" @abrir="abrir('fatores')" />
            <AtalhoPopup
              icone="etiqueta" titulo="Seu preço x mercado" cor="#a4d007"
              :texto="analisePreco ? analisePreco.veredito.titulo : 'Análise indisponível'"
              :carregando="carregandoPreco" :desativado="!analisePreco" @abrir="abrir('preco')"
            />
            <AtalhoPopup
              icone="lampada" titulo="Insights" cor="#f5a623"
              :texto="`${insights.length} pontos sobre o resultado`" :carregando="gerando" @abrir="abrir('insights')"
            />
            <AtalhoPopup
              icone="alvo" titulo='E se...?' cor="#66c0f4" :texto="melhorCenario"
              :carregando="carregandoCenarios" :desativado="!cenarios.length" @abrir="abrir('cenarios')"
            />
          </div>

          <p class="modelo-info">
            Modelo: {{ resultado.modelo?.nome }}
            <template v-if="roc"> · ROC AUC {{ roc.toFixed(3) }} na validação</template>
          </p>
        </template>
      </div>
    </div>

    <!-- Pop-up: formulário do jogo -->
    <JanelaPopup v-model="popupJogo" titulo="Seu jogo" subtitulo="Descreva o jogo que você vai lançar" tamanho="m">
      <form id="form-jogo" class="formulario" @submit.prevent="prever">
        <fieldset>
          <legend>Sobre o jogo</legend>
          <label>Nome (opcional)
            <input v-model="entrada.nome" placeholder="Ex.: Lendas do Cerrado" />
          </label>
          <div class="campo">
            <span>Gêneros <small class="contador">{{ entrada.generos.length }} escolhido(s)</small></span>
            <div class="chips">
              <button
                v-for="g in GENEROS" :key="g" type="button"
                :class="['chip', { ativo: entrada.generos.includes(g) }]"
                @click="alternar(entrada.generos, g)"
              >{{ g }}</button>
            </div>
          </div>
        </fieldset>

        <fieldset>
          <legend>Lançamento</legend>
          <div class="campo">
            <span>Plataformas</span>
            <div class="chips">
              <button
                v-for="p in PLATAFORMAS" :key="p.id" type="button"
                :class="['chip', { ativo: entrada.plataformas.includes(p.id) }]"
                @click="alternar(entrada.plataformas, p.id)"
              >{{ p.nome }}</button>
            </div>
          </div>
          <div class="linha">
            <label>Preço (US$)
              <input :value="precoTexto" type="text" inputmode="decimal" placeholder="0.00" @input="digitarPreco" @blur="sairDoPreco" />
            </label>
            <label>Ano de lançamento
              <input v-model.number="entrada.ano" type="number" min="1997" max="2035" />
            </label>
          </div>
        </fieldset>

        <fieldset>
          <legend>Detalhes</legend>
          <div class="linha">
            <label>Idade mínima
              <select v-model.number="entrada.idadeMinima">
                <option :value="0">Livre</option>
                <option :value="10">10+</option>
                <option :value="13">13+</option>
                <option :value="17">17+</option>
                <option :value="18">18+</option>
              </select>
            </label>
            <label>Conquistas: <b>{{ entrada.conquistas }}</b>
              <input v-model.number="entrada.conquistas" type="range" min="0" max="150" class="slider" />
            </label>
          </div>
          <label class="check">
            <input v-model="entrada.multiplayer" type="checkbox" /> Possui multiplayer
          </label>
        </fieldset>
        <p v-if="!podeEnviar" class="falta">Escolha pelo menos um gênero e uma plataforma.</p>
      </form>
      <template #rodape>
        <button type="button" class="btn btn-escuro" @click="popup = null">Salvar e fechar</button>
        <button type="submit" form="form-jogo" class="btn btn-verde" :disabled="enviando || !podeEnviar">Prever avaliação</button>
      </template>
    </JanelaPopup>

    <template v-if="resultado">
      <!-- Pop-up: fatores -->
      <JanelaPopup v-model="popupFatores" titulo="O que mais pesou" cor="#b77cf2" tamanho="m"
                   :subtitulo="`Chance de ${pct}% · ${veredito.texto}`">
        <p class="explica">Pontos percentuais que cada característica soma ou tira, comparado a um jogo típico do dataset.</p>
        <ul class="fatores">
          <li v-for="f in resultado.fatores" :key="f.nome" :title="`${EXPLICA_FATOR[f.nome] ?? f.nome}: ${f.valor >= 0 ? 'soma' : 'tira'} ${Math.abs(f.valor).toFixed(1)} pontos percentuais`">
            <span class="nome">{{ f.nome }}</span>
            <div class="trilho">
              <i :class="f.valor >= 0 ? 'pos' : 'neg'" :style="{ width: (Math.abs(f.valor) / maiorFator()) * 50 + '%' }" />
            </div>
            <span class="num" :class="f.valor >= 0 ? 'pos' : 'neg'">{{ f.valor >= 0 ? '+' : '' }}{{ f.valor.toFixed(1) }}</span>
          </li>
        </ul>
        <p class="modelo-info">
          Modelo: {{ resultado.modelo?.nome }}
          <template v-if="roc"> · ROC AUC {{ roc.toFixed(3) }} na validação</template>
          <InfoBotao titulo="Sobre as previsões" lado="cima">
            <p>A chance é uma <b>estimativa estatística</b>: o modelo olha jogos já lançados com perfil parecido com o seu.</p>
            <p>Ela não é uma garantia. Qualidade, marketing e o momento do lançamento também pesam e não estão nos dados.</p>
          </InfoBotao>
        </p>
      </JanelaPopup>

      <!-- Pop-up: preço -->
      <JanelaPopup v-if="analisePreco" v-model="popupPreco" titulo="Seu preço x mercado" cor="#a4d007" tamanho="m"
                   subtitulo="Comparado com os lançamentos recentes do seu gênero">
        <AnalisePreco :analise="analisePreco" class="sem-moldura" />
      </JanelaPopup>

      <!-- Pop-up: insights -->
      <JanelaPopup v-model="popupInsights" titulo="Insights do resultado" cor="#f5a623" tamanho="m"
                   subtitulo="O resultado explicado em linguagem simples">
        <InsightsLista :itens="insights" />
      </JanelaPopup>

      <!-- Pop-up: simulações -->
      <JanelaPopup v-model="popupCenarios" titulo="E se...? Simulações no modelo" tamanho="g"
                   :subtitulo="`Seu jogo hoje: ${pct}% de chance`">
        <p class="explica">Cada linha é o seu jogo com <b>uma</b> mudança, rodado de novo no modelo. <b>Aplicar</b> usa a mudança no seu jogo e gera tudo de novo.</p>
        <ul class="cenarios">
          <li v-for="c in cenarios" :key="c.nome">
            <span class="nome">{{ c.nome }}</span>
            <div class="trilho">
              <i :class="c.delta >= 0 ? 'pos' : 'neg'" :style="{ width: (Math.abs(c.delta) / maiorDelta()) * 50 + '%' }" />
            </div>
            <span class="num" :class="c.delta >= 0 ? 'pos' : 'neg'">{{ Math.round(c.probabilidade * 100) }}% <small>({{ c.delta >= 0 ? '+' : '' }}{{ c.delta.toFixed(1) }})</small></span>
            <button type="button" class="aplicar" :disabled="enviando" @click="aplicarCenario(c)">Aplicar</button>
          </li>
        </ul>
      </JanelaPopup>

      <!-- Pop-up: chat -->
      <JanelaPopup ref="janelaChat" v-model="popupChat" titulo="Pergunte sobre o resultado" minimizavel cor="#a4d007" tamanho="g"
                   subtitulo="Os agentes recebem o seu jogo, a previsão, os fatores e as simulações junto com a pergunta">
        <ChatPainel
          v-if="!gerando"
          titulo="Chat com os agentes"
          :boas-vindas="`Previsão pronta: ${pct}% de chance. Quer entender o porquê ou saber o que mudar? Pergunte!`"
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
.origem, .aviso {
  display: flex; align-items: center; gap: 0.5rem; margin: 0 0 1.2rem; padding: 0.55rem 0.8rem; font-size: 0.85rem;
  background: rgba(102, 192, 244, 0.1); border-left: 3px solid var(--destaque); border-radius: 2px;
}
.aviso { background: rgba(245, 166, 35, 0.1); border-left-color: var(--laranja); margin-bottom: 0.9rem; }
.origem b { color: #fff; }

.layout { display: grid; grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.1fr); gap: 1.5rem; align-items: start; }
.bloco { padding: 1.2rem; scroll-margin-top: 130px; }

/* Resumo do jogo */
.jogo { display: flex; flex-direction: column; gap: 0.9rem; }
.jogo .titulo-secao { margin-bottom: 0; }
.editar {
  margin-left: auto; display: inline-flex; align-items: center; gap: 0.3rem; padding: 0.2rem 0.6rem; cursor: pointer;
  border-radius: 2px; border: 1px solid rgba(102, 192, 244, 0.35); background: rgba(102, 192, 244, 0.1); color: var(--destaque);
  font-size: 0.72rem; letter-spacing: 0.06em; text-transform: uppercase;
}
.editar:hover:not(:disabled) { background: var(--destaque); color: #fff; }
.ficha {
  display: flex; flex-direction: column; gap: 0.7rem; width: 100%; padding: 1rem; text-align: left; cursor: pointer; color: var(--texto);
  background: rgba(0, 0, 0, 0.28); border: 1px dashed #3d4f63; border-radius: 4px; transition: border-color 0.15s, background 0.15s;
}
.ficha:hover:not(:disabled) { border-color: var(--destaque); background: rgba(102, 192, 244, 0.06); }
.ficha:disabled { cursor: default; }
.nome-jogo { color: #fff; font-size: 1.15rem; font-weight: 600; }
.tags-jogo { display: flex; flex-wrap: wrap; gap: 0.3rem; }
.falta-tag { background: rgba(245, 166, 35, 0.15); color: var(--laranja); }
dl { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; margin: 0; }
dl div { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; }
dt { font-size: 0.66rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--texto-fraco); }
dd { margin: 0; font-size: 0.86rem; color: #fff; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Formulário (no pop-up) */
.formulario { display: flex; flex-direction: column; gap: 1rem; }
fieldset { border: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.8rem; min-width: 0; }
fieldset + fieldset { padding-top: 1rem; border-top: 1px solid rgba(42, 63, 85, 0.6); }
legend { padding: 0; margin-bottom: 0.7rem; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--destaque); }
label, .campo { display: flex; flex-direction: column; gap: 0.4rem; font-size: 0.85rem; color: var(--texto-fraco); }
.contador { margin-left: 0.4rem; font-size: 0.72rem; color: var(--texto-fraco); opacity: 0.8; }
.linha { display: grid; grid-template-columns: 1fr 1fr; gap: 0.8rem; }
.chips { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.chip { display: inline-flex; align-items: center; gap: 0.3rem; background: rgba(0, 0, 0, 0.3); color: var(--texto); border: 1px solid #3d4f63; border-radius: 2px; padding: 0.3rem 0.6rem; font-size: 0.78rem; cursor: pointer; }
.chip:hover { border-color: var(--destaque); }
.chip.ativo { background: var(--destaque); border-color: var(--destaque); color: #fff; }
.check { flex-direction: row; align-items: center; gap: 0.5rem; color: var(--texto); }
.slider { padding: 0; accent-color: var(--destaque); box-shadow: none; border: none; background: none; }
.falta { margin: 0; font-size: 0.78rem; color: var(--laranja); }
.falta b { color: #fff; }
.grande { display: flex; justify-content: center; align-items: center; gap: 0.5rem; padding: 0.8rem; font-size: 1rem; letter-spacing: 0.04em; }
.spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }

/* Resultado */
.vazio { color: var(--texto-fraco); font-size: 0.88rem; }
.vazio > p { margin: 0 0 0.7rem; }
.vazio b { color: var(--texto); }
.progresso-topo { margin-bottom: 1.1rem; }
.resultado .esqueleto { padding: 0.4rem 0 0; }
.subtitulo { display: flex; align-items: baseline; gap: 0.5rem; margin: 0 0 0.6rem; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--texto-fraco); }
.subtitulo small { font-size: 0.66rem; text-transform: none; letter-spacing: 0; opacity: 0.8; }

.destaque {
  display: flex; flex-direction: column; align-items: center; gap: 0.3rem;
  padding: 1.2rem; margin-bottom: 1.2rem; background: rgba(0, 0, 0, 0.35); border-radius: 3px; border-left: 3px solid;
}
.rotulo { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--texto-fraco); }
.valor { font-size: 2.8rem; line-height: 1; text-shadow: 0 0 18px rgba(0, 0, 0, 0.4); }
.veredito { font-size: 0.9rem; }
.medidor { width: 100%; height: 8px; margin: 0.4rem 0; background: #0e141b; border-radius: 4px; overflow: hidden; }
.medidor i { display: block; height: 100%; animation: enche 0.8s ease-out both; transform-origin: left; }
.faixa { font-size: 0.75rem; color: var(--texto-fraco); }

.explica { margin: 0 0 0.9rem; font-size: 0.8rem; color: var(--texto-fraco); line-height: 1.45; }
.explica b { color: var(--texto); }
.fatores { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.6rem; }
.fatores li { display: grid; grid-template-columns: 150px 1fr 48px; align-items: center; gap: 0.6rem; font-size: 0.84rem; }
.trilho { position: relative; height: 8px; background: #0e141b; border-radius: 4px; }
.trilho::before { content: ''; position: absolute; left: 50%; top: -2px; bottom: -2px; width: 1px; background: #3d4f63; }
.trilho i { position: absolute; top: 0; bottom: 0; border-radius: 4px; animation: enche 0.6s ease-out both; }
.trilho i.pos { left: 50%; background: var(--verde); transform-origin: left; }
.trilho i.neg { right: 50%; background: var(--vermelho); transform-origin: right; }
.num { text-align: right; font-family: Consolas, monospace; }
.num.pos { color: var(--verde); }
.num.neg { color: var(--vermelho); }
.modelo-info { display: flex; align-items: center; gap: 0.35rem; flex-wrap: wrap; margin: 1rem 0 0; font-size: 0.72rem; color: #5b6875; }

.cenarios { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
.cenarios li { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr) 90px auto; align-items: center; gap: 0.6rem; font-size: 0.84rem; padding: 0.35rem 0.5rem; border-radius: 3px; }
.cenarios li:hover { background: rgba(102, 192, 244, 0.05); }
.cenarios .num small { font-size: 0.7rem; opacity: 0.8; }
.aplicar { background: rgba(103, 193, 245, 0.1); color: var(--destaque); border: 1px solid rgba(103, 193, 245, 0.25); border-radius: 2px; padding: 0.25rem 0.6rem; font-size: 0.74rem; cursor: pointer; }
.aplicar:hover:not(:disabled) { background: var(--destaque); color: #fff; }
.aplicar:disabled { opacity: 0.4; cursor: not-allowed; }

/* Componentes que já são cartões ficam sem moldura dentro do pop-up */
.cartao.sem-moldura { background: none; border: none; box-shadow: none; padding: 0; }

@keyframes gira { to { transform: rotate(360deg); } }
@keyframes enche { from { transform: scaleX(0); } }

@media (max-width: 860px) {
  .layout { grid-template-columns: 1fr; }
}
@media (max-width: 480px) {
  .linha { grid-template-columns: 1fr; }
  .previa { grid-template-columns: 1fr; }
  dl { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .fatores li { grid-template-columns: 110px 1fr 44px; }
  .cenarios li { grid-template-columns: 1fr 76px auto; }
  .cenarios .trilho { display: none; }
}
</style>
