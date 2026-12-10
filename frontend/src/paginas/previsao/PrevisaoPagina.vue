<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AnalisePreco from '@/componentes/AnalisePreco.vue'
import CabecalhoFerramenta from '@/componentes/CabecalhoFerramenta.vue'
import ChatPainel from '@/componentes/ChatPainel.vue'
import InfoBotao from '@/componentes/InfoBotao.vue'
import InsightsLista from '@/componentes/InsightsLista.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import ProgressoGeracao from '@/componentes/ProgressoGeracao.vue'
import { preverAvaliacao } from '@/servicos/api'
import { PLATAFORMAS as INFO_PLATAFORMAS } from '@/servicos/catalogo'
import { GENEROS } from '@/servicos/dadosDemo'
import { EXPLICA_FATOR, contextoPrevisao, insightsPrevisao, simularCenarios } from '@/servicos/insights'
import { emReal, formatarCotacao, moeda } from '@/servicos/moeda'
import { analisarPreco, contextoPreco } from '@/servicos/precos'
import { AGENTES, estado, executarTarefaDemo, reproduzirPassosDaApi } from '@/servicos/orquestrador'
import { criarProgresso, esperar, rolarAte, rolarSeEscondido } from '@/servicos/progresso'

// Etapas da página (barra numerada do cabeçalho).
const ETAPAS_PAGINA = [
  { texto: 'Descreva o jogo', alvo: 'etapa-entrada' },
  { texto: 'Gere a previsão', alvo: 'etapa-resultado' },
  { texto: 'Veja a análise', alvo: 'etapa-analise' },
  { texto: 'Pergunte no chat', alvo: 'etapa-chat' },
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

// O modelo trabalha em dólar; com R$ selecionado o campo aceita reais e converte pela cotação.
// O campo guarda o texto digitado do jeito que está (aceita vírgula ou ponto) e só o reformata
// ao sair dele ou quando a moeda muda, para não "pular" o valor enquanto a pessoa digita.
const PRECO_MAX = { usd: 1000, brl: 6000 }
const precoTexto = ref('')

function formatarCampoPreco() {
  const valor = emReal() ? entrada.preco * moeda.cotacao.usd_brl : entrada.preco
  const texto = valor.toFixed(2)
  precoTexto.value = emReal() ? texto.replace('.', ',') : texto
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
  const limitado = Math.min(n, emReal() ? PRECO_MAX.brl : PRECO_MAX.usd)
  entrada.preco = emReal() ? limitado / moeda.cotacao.usd_brl : limitado
}

function sairDoPreco() {
  if (lerPreco(precoTexto.value) === null) entrada.preco = 0
  entrada.preco = Math.round(entrada.preco * 100) / 100
  formatarCampoPreco()
}

formatarCampoPreco()
watch(emReal, formatarCampoPreco)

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
const cardsNovos = computed(() => [analisePreco.value, true, cenarios.value.length, true].filter(Boolean).length)
const enviando = computed(() => estado.rodando || aguardandoApi.value || gerando.value)
const podeEnviar = computed(() => entrada.generos.length > 0 && entrada.plataformas.length > 0)
</script>

<template>
  <section>
    <CabecalhoFerramenta titulo="Previsão de avaliação" :etapas="ETAPAS_PAGINA" :atual="etapaAtual" :gerando="gerando">
      Descreva o seu jogo e veja a <b>chance de ele ser bem avaliado</b> na Steam (80% ou mais de avaliações positivas),
      o que pesou, se o <b>preço</b> está alinhado com o mercado e o que mudar para melhorar.
    </CabecalhoFerramenta>

    <p v-if="origem" class="origem">
      Formulário preenchido a partir de <b>{{ origem }}</b>. Ajuste o que quiser e clique em Prever avaliação.
    </p>

    <div class="layout">
      <!-- 1. Entrada -->
      <form id="etapa-entrada" class="area-entrada formulario cartao" @submit.prevent="prever">
        <div class="titulo-secao"><span class="num-etapa">1</span> Seu jogo</div>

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
            <label>Preço ({{ emReal() ? 'R$' : 'US$' }})
              <input :value="precoTexto" type="text" inputmode="decimal" :placeholder="emReal() ? '0,00' : '0.00'" @input="digitarPreco" @blur="sairDoPreco" />
              <small v-if="emReal()" class="conversao">= US$ {{ entrada.preco.toFixed(2) }} para o modelo · {{ formatarCotacao() }}</small>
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
        <button class="btn btn-verde grande" :disabled="enviando || !podeEnviar">
          <span v-if="enviando" class="spinner" />
          {{ enviando ? 'Gerando previsão...' : resultado ? 'Prever de novo' : 'Prever avaliação' }}
        </button>
      </form>

      <!-- 2. Resultado -->
      <div id="etapa-resultado" ref="painelResultado" class="area-resultado resultado cartao" :class="{ novo: destacar }">
        <div class="titulo-secao"><span class="num-etapa">2</span> Resultado</div>

        <p v-if="aviso" class="aviso">{{ aviso }}</p>

        <div v-if="!gerando && !resultado" class="vazio">
          <p>Preencha o formulário e clique em <b>Prever avaliação</b>. Você vai receber:</p>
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
          <div class="linha-fake alta" /><div class="linha-fake media" /><div class="linha-fake" /><div class="linha-fake curta" />
        </div>

        <template v-if="resultado">
          <div class="destaque entra" :style="{ borderLeftColor: veredito.cor }">
            <span class="rotulo">Chance de ser bem avaliado</span>
            <span class="valor" :style="{ color: veredito.cor }">{{ pct }}%</span>
            <span class="veredito" :style="{ color: veredito.cor }">{{ veredito.texto }}</span>
            <div class="medidor"><i :style="{ width: pct + '%', background: veredito.cor }" /></div>
            <span class="faixa">"Bem avaliado" = {{ resultado.definicao }}</span>
          </div>

          <div class="entra" style="--i: 1">
            <div class="subtitulo">O que mais pesou</div>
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
          </div>

          <div v-if="!gerando" class="aviso-pronto">
            <strong>✓ Análise pronta: {{ cardsNovos }} cards gerados abaixo</strong>
            <button type="button" class="btn" @click="rolarAte('etapa-analise')">Ver análise ↓</button>
          </div>
        </template>
      </div>

      <OrquestradorPainel class="area-orquestrador" recolhivel :aberto-inicial="false" />
    </div>

    <!-- 3. Análise e 4. Chat: aparecem assim que a chance fica pronta, com esqueletos no lugar do que ainda está sendo gerado -->
    <template v-if="resultado">
      <h2 id="etapa-analise" class="secao">
        <span class="num-etapa">3</span> Análise do resultado
        <small v-if="gerando">gerando...</small>
      </h2>

      <div class="grade-analise">
        <div v-if="carregandoPreco" class="cartao esqueleto">
          <span class="gerando-rotulo">Comparando seu preço com o mercado...</span>
          <div class="linha-fake media" /><div class="linha-fake alta" /><div class="linha-fake" />
        </div>
        <AnalisePreco v-else-if="analisePreco" :analise="analisePreco" class="entra" :class="{ novo: destacar }" />

        <div v-if="gerando" class="cartao esqueleto">
          <span class="gerando-rotulo">{{ carregandoCenarios ? 'Aguardando as simulações para gerar os insights...' : 'Montando os insights...' }}</span>
          <div class="linha-fake alta" /><div class="linha-fake alta" /><div class="linha-fake media" />
        </div>
        <div v-else class="cartao bloco entra" :class="{ novo: destacar }" style="--i: 1">
          <div class="titulo-secao">Insights do resultado</div>
          <InsightsLista :itens="insights" />
        </div>

        <div v-if="carregandoCenarios" class="cartao esqueleto largo">
          <span class="gerando-rotulo">Rodando o modelo com variações do seu jogo...</span>
          <div class="linha-fake" /><div class="linha-fake" /><div class="linha-fake" /><div class="linha-fake media" />
        </div>
        <div v-else-if="cenarios.length" class="cartao bloco largo entra" :class="{ novo: destacar }" style="--i: 2">
          <div class="titulo-secao">E se...? Simulações no modelo</div>
          <p class="explica">Cada linha é o seu jogo com <b>uma</b> mudança, rodado de novo no modelo. <b>Aplicar</b> usa a mudança no formulário e gera tudo de novo.</p>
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
        </div>
      </div>

      <h2 id="etapa-chat" class="secao"><span class="num-etapa">4</span> Pergunte sobre o resultado</h2>
      <ChatPainel
        v-if="!gerando"
        titulo="Chat com os agentes"
        descricao="Os agentes recebem o seu jogo, a previsão, os fatores e as simulações junto com a pergunta."
        :boas-vindas="`Previsão pronta: ${pct}% de chance. Quer entender o porquê ou saber o que mudar? Pergunte!`"
        :sugestoes="sugestoesChat"
        :contexto="contexto"
        altura="320px"
        class="entra" :class="{ novo: destacar }" style="--i: 3"
      />
      <div v-else class="cartao esqueleto">
        <span class="gerando-rotulo">O chat abre quando a análise terminar...</span>
        <div class="linha-fake alta" /><div class="linha-fake media" />
      </div>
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

/* Desktop: entrada | resultado, orquestrador embaixo da entrada. Celular: entrada, resultado, orquestrador. */
.layout {
  display: grid; gap: 1.5rem; align-items: start;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  grid-template-rows: auto 1fr;
  grid-template-areas: 'entrada resultado' 'orquestrador resultado';
}
.area-entrada { grid-area: entrada; }
.area-resultado { grid-area: resultado; scroll-margin-top: 130px; }
.area-orquestrador { grid-area: orquestrador; }
.grade-analise { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }
.grade-analise .largo { grid-column: 1 / -1; }

/* Formulário em grupos */
.formulario { padding: 1.2rem; display: flex; flex-direction: column; gap: 1rem; scroll-margin-top: 130px; }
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
.conversao { display: block; margin-top: 0.25rem; font-size: 0.72rem; color: var(--texto-fraco); }
.falta { margin: 0; font-size: 0.78rem; color: var(--laranja); }
.grande { display: flex; justify-content: center; align-items: center; gap: 0.5rem; padding: 0.8rem; font-size: 1rem; letter-spacing: 0.04em; }
.spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }

/* Resultado */
.resultado { padding: 1.2rem; }
.vazio { color: var(--texto-fraco); font-size: 0.88rem; }
.vazio > p { margin: 0 0 0.7rem; }
.vazio b { color: var(--texto); }
.progresso-topo { margin-bottom: 1.1rem; }
.resultado .esqueleto { padding: 0.4rem 0 0; }
.subtitulo { margin: 0 0 0.6rem; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--texto-fraco); }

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

.explica { margin: -0.2rem 0 0.8rem; font-size: 0.75rem; color: var(--texto-fraco); }
.explica b { color: var(--texto); }
.fatores { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.55rem; }
.fatores li { display: grid; grid-template-columns: 140px 1fr 48px; align-items: center; gap: 0.6rem; font-size: 0.82rem; }
.trilho { position: relative; height: 8px; background: #0e141b; border-radius: 4px; }
.trilho::before { content: ''; position: absolute; left: 50%; top: -2px; bottom: -2px; width: 1px; background: #3d4f63; }
.trilho i { position: absolute; top: 0; bottom: 0; border-radius: 4px; }
.trilho i.pos { left: 50%; background: var(--verde); }
.trilho i.neg { right: 50%; background: var(--vermelho); }
.num { text-align: right; font-family: Consolas, monospace; }
.num.pos { color: var(--verde); }
.num.neg { color: var(--vermelho); }
.modelo-info { display: flex; align-items: center; gap: 0.35rem; flex-wrap: wrap; margin: 1rem 0 0; font-size: 0.72rem; color: #5b6875; }

/* Análise */
.bloco { padding: 1.2rem; }
.cenarios { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
.cenarios li { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr) 82px auto; align-items: center; gap: 0.55rem; font-size: 0.8rem; }
.cenarios .num small { font-size: 0.68rem; opacity: 0.8; }
.aplicar { background: rgba(103, 193, 245, 0.1); color: var(--destaque); border: 1px solid rgba(103, 193, 245, 0.25); border-radius: 2px; padding: 0.2rem 0.5rem; font-size: 0.72rem; cursor: pointer; }
.aplicar:hover:not(:disabled) { background: var(--destaque); color: #fff; }
.aplicar:disabled { opacity: 0.4; cursor: not-allowed; }

@keyframes gira { to { transform: rotate(360deg); } }
@keyframes enche { from { transform: scaleX(0); } }

@media (max-width: 860px) {
  .layout { grid-template-columns: 1fr; grid-template-rows: none; grid-template-areas: 'entrada' 'resultado' 'orquestrador'; }
  .grade-analise { grid-template-columns: 1fr; }
}
@media (max-width: 480px) {
  .linha { grid-template-columns: 1fr; }
  .previa { grid-template-columns: 1fr; }
  .fatores li { grid-template-columns: 110px 1fr 44px; }
  .cenarios li { grid-template-columns: 1fr 70px auto; }
  .cenarios .trilho { display: none; }
}
</style>
