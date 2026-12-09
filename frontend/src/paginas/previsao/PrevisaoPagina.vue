<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AnalisePreco from '@/componentes/AnalisePreco.vue'
import ChatPainel from '@/componentes/ChatPainel.vue'
import InfoBotao from '@/componentes/InfoBotao.vue'
import InsightsLista from '@/componentes/InsightsLista.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import { preverAvaliacao } from '@/servicos/api'
import { PLATAFORMAS as INFO_PLATAFORMAS } from '@/servicos/catalogo'
import { GENEROS } from '@/servicos/dadosDemo'
import { EXPLICA_FATOR, contextoPrevisao, insightsPrevisao, respostaDemoPrevisao, simularCenarios } from '@/servicos/insights'
import { emReal, formatarCotacao, moeda } from '@/servicos/moeda'
import { analisarPreco, contextoPreco } from '@/servicos/precos'
import { AGENTES, estado, executarTarefaDemo, reproduzirPassosDaApi } from '@/servicos/orquestrador'

const oraculo = AGENTES.agente_modelo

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
const carregandoCenarios = ref(false)
const corpoUsado = ref(null) // o que foi enviado na última previsão (para insights e chat)
const nomeUsado = ref('')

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
  const corpo = corpoDaRequisicao()
  corpoUsado.value = corpo
  nomeUsado.value = entrada.nome
  const titulo = `Prever avaliação: ${entrada.nome || 'jogo sem nome'}`
  try {
    aguardandoApi.value = true
    const r = await preverAvaliacao(corpo).finally(() => { aguardandoApi.value = false })
    modo.value = 'api'
    await reproduzirPassosDaApi(titulo, r.passos)
    resultado.value = r
    await calcularCenarios(corpo, r, preverAvaliacao)
  } catch (erro) {
    if (resultado.value) return
    modo.value = 'demo'
    aviso.value = `API indisponível (${erro.message}). Mostrando uma simulação.`
    const r = previsaoDemo(corpo)
    await executarTarefaDemo(titulo, [
      [150, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Requisição da página de previsão' }],
      [350, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_modelo', detalhe: 'Pedido de previsão' }],
      [250, { tipo: 'agente_inicio', agente: 'agente_modelo', detalhe: 'Simulação local (API offline)' }],
      [600, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'preparar_features', detalhe: `${corpo.generos.length} gêneros · ${corpo.plataformas.length} plataformas` }],
      [700, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever_bem_avaliado', detalhe: `${Math.round(r.probabilidade * 100)}% de chance` }],
      [300, { tipo: 'agente_fim', agente: 'agente_modelo', detalhe: 'Previsão pronta' }],
      [200, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Resultado enviado para a tela' }],
    ])
    resultado.value = r
    await calcularCenarios(corpo, r, async (c) => previsaoDemo(c))
  }
}

// Testa variações do jogo no modelo para descobrir o que aumentaria (ou derrubaria) a chance.
async function calcularCenarios(corpo, r, preditor) {
  carregandoCenarios.value = true
  analisarPreco(corpo).then((a) => { analisePreco.value = a }).catch(() => {})
  try {
    cenarios.value = await simularCenarios(corpo, r.probabilidade, preditor)
  } finally {
    carregandoCenarios.value = false
  }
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
const respostaDemo = computed(() => {
  if (!resultado.value) return null
  const base = respostaDemoPrevisao(resultado.value, cenarios.value)
  const analise = analisePreco.value
  return (pergunta) => (analise && /pre[çc]o|caro|barat|cobrar|valor/i.test(pergunta)
    ? `${analise.veredito.titulo}: ${analise.explicacao}\n\n${base(pergunta)}`
    : base(pergunta))
})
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
</script>

<template>
  <section>
    <nav class="trilha"><RouterLink to="/ferramentas">Ferramentas</RouterLink> <span>/</span> Previsão de avaliação</nav>
    <h1 class="titulo">
      Previsão de avaliação
      <span v-if="modo === 'demo'" class="selo-demo">DEMO</span>
      <span v-else-if="modo === 'api'" class="selo-api">MODELO REAL</span>
    </h1>
    <p class="sub">
      Vai lançar um jogo? Descreva como ele é e descubra, com base em jogos que já estão na Steam:
      se o <b>seu preço está alinhado com os lançamentos recentes</b> do gênero e qual a <b>chance de ser bem avaliado</b>
      (80% ou mais de avaliações positivas). Depois, veja o que ajudou, o que atrapalhou, simulações do tipo "e se...?"
      e pergunte o que quiser no chat.
    </p>
    <p v-if="origem" class="origem">
      Formulário preenchido a partir de <b>{{ origem }}</b>. Ajuste o que quiser e clique em Prever avaliação.
    </p>

    <div class="layout">
      <form class="formulario cartao" @submit.prevent="prever">
        <div class="titulo-secao">Seu jogo</div>

        <label>Nome (opcional)
          <input v-model="entrada.nome" placeholder="Ex.: Lendas do Cerrado" />
        </label>

        <div class="campo">
          <span>Gêneros</span>
          <div class="chips">
            <button
              v-for="g in GENEROS" :key="g" type="button"
              :class="['chip', { ativo: entrada.generos.includes(g) }]"
              @click="alternar(entrada.generos, g)"
            >{{ g }}</button>
          </div>
        </div>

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
          <label>
            <span class="rotulo-icone">Preço ({{ emReal() ? 'R$' : 'US$' }})</span>
            <input :value="precoTexto" type="text" inputmode="decimal" :placeholder="emReal() ? '0,00' : '0.00'" @input="digitarPreco" @blur="sairDoPreco" />
            <small v-if="emReal()" class="conversao">= US$ {{ entrada.preco.toFixed(2) }} para o modelo · {{ formatarCotacao() }}</small>
          </label>
          <label><span class="rotulo-icone">Ano de lançamento</span>
            <input v-model.number="entrada.ano" type="number" min="1997" max="2035" />
          </label>
        </div>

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

        <button class="btn btn-verde grande" :disabled="estado.rodando || aguardandoApi || !entrada.generos.length || !entrada.plataformas.length">
          
          {{ estado.rodando || aguardandoApi ? 'Calculando...' : 'Prever avaliação' }}
        </button>
      </form>

      <div class="coluna">
        <div class="resultado cartao">
          <div class="titulo-secao">Resultado</div>

          <p v-if="aviso" class="aviso">{{ aviso }}</p>

          <div v-if="aguardandoApi" class="carregando">
            <div class="barra"><i /></div>
            <p>Enviando o pedido para a API... Se ela estava dormindo (plano gratuito do Render), a primeira resposta pode levar até ~50 s.</p>
          </div>

          <div v-else-if="estado.rodando && !resultado" class="carregando">
            <div class="barra"><i /></div>
            <p>O {{ oraculo.nome }} está processando...</p>
          </div>

          <div v-else-if="!resultado" class="vazio">
            <p>Preencha o formulário e clique em <b>Prever avaliação</b>.</p>
          </div>

          <template v-else>
            <div class="destaque" :style="{ borderLeftColor: veredito.cor }">
              <span class="rotulo">Chance de ser bem avaliado</span>
              <span class="valor" :style="{ color: veredito.cor }">{{ pct }}%</span>
              <span class="veredito" :style="{ color: veredito.cor }">{{ veredito.texto }}</span>
              <div class="medidor"><i :style="{ width: pct + '%', background: veredito.cor }" /></div>
              <span class="faixa">"Bem avaliado" = {{ resultado.definicao }}</span>
            </div>

            <div class="titulo-secao">O que mais pesou</div>
            <p class="explica">Pontos percentuais que cada característica soma ou tira, comparado a um jogo típico do dataset.</p>
            <ul class="fatores">
              <li v-for="f in resultado.fatores" :key="f.nome" :title="`${EXPLICA_FATOR[f.nome] ?? f.nome}: ${f.valor >= 0 ? 'soma' : 'tira'} ${Math.abs(f.valor).toFixed(1)} pontos percentuais`">
                <span class="nome">{{ f.nome }}</span>
                <div class="trilho">
                  <i
                    :class="f.valor >= 0 ? 'pos' : 'neg'"
                    :style="{ width: (Math.abs(f.valor) / maiorFator()) * 50 + '%' }"
                  />
                </div>
                <span class="num" :class="f.valor >= 0 ? 'pos' : 'neg'">
                  {{ f.valor >= 0 ? '+' : '' }}{{ f.valor.toFixed(1) }}
                </span>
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
          </template>
        </div>

        <OrquestradorPainel />
      </div>
    </div>

    <!-- Insights e chat sobre o resultado -->
    <div v-if="resultado" class="insights-area">
      <div class="coluna">
        <AnalisePreco v-if="analisePreco" :analise="analisePreco" />

        <div class="cartao bloco">
          <div class="titulo-secao">Insights do resultado</div>
          <InsightsLista :itens="insights" />
        </div>

        <div class="cartao bloco">
          <div class="titulo-secao">E se...? Simulações no modelo</div>
          <p class="explica">Cada linha é o seu jogo com <b>uma</b> mudança, rodado de novo no modelo. Clique em <b>Aplicar</b> para usar a mudança no formulário.</p>
          <div v-if="carregandoCenarios" class="carregando"><div class="barra"><i /></div><p>Testando variações...</p></div>
          <ul v-else class="cenarios">
            <li v-for="c in cenarios" :key="c.nome">
              
              <span class="nome">{{ c.nome }}</span>
              <div class="trilho">
                <i :class="c.delta >= 0 ? 'pos' : 'neg'" :style="{ width: (Math.abs(c.delta) / maiorDelta()) * 50 + '%' }" />
              </div>
              <span class="num" :class="c.delta >= 0 ? 'pos' : 'neg'">{{ Math.round(c.probabilidade * 100) }}% <small>({{ c.delta >= 0 ? '+' : '' }}{{ c.delta.toFixed(1) }})</small></span>
              <button type="button" class="aplicar" :disabled="estado.rodando" @click="aplicarCenario(c)">Aplicar</button>
            </li>
          </ul>
        </div>
      </div>

      <ChatPainel
        titulo="Pergunte sobre o resultado"
        descricao="Os agentes recebem o seu jogo, a previsão, os fatores e as simulações junto com a pergunta."
        :boas-vindas="`Previsão pronta: ${pct}% de chance. Quer entender o porquê ou saber o que mudar? Pergunte!`"
        :sugestoes="sugestoesChat"
        :contexto="contexto"
        :resposta-demo="respostaDemo"
        altura="340px"
      />
    </div>
  </section>
</template>

<style scoped>
.sub { color: var(--texto-fraco); line-height: 1.5; max-width: 760px; margin: 0.4rem 0 1.2rem; }
.sub b { color: var(--texto); }
.origem, .aviso {
  display: flex; align-items: center; gap: 0.5rem; margin: 0 0 1.2rem; padding: 0.55rem 0.8rem; font-size: 0.85rem;
  background: rgba(102, 192, 244, 0.1); border-left: 3px solid var(--destaque); border-radius: 2px;
}
.aviso { background: rgba(245, 166, 35, 0.1); border-left-color: var(--laranja); margin-bottom: 0.9rem; }
.origem b { color: #fff; }
.trilha { display: flex; align-items: center; gap: 0.35rem; font-size: 0.8rem; color: var(--texto-fraco); margin-bottom: 0.5rem; }
.trilha a { display: inline-flex; align-items: center; gap: 0.3rem; color: var(--destaque); text-decoration: none; }
.trilha a:hover { text-decoration: underline; }
.sub i { color: var(--texto); }
.insights-area { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; margin-top: 1.5rem; }
.bloco { padding: 1.2rem; }
.explica b { color: var(--texto); }
.cenarios { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
.cenarios li { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr) 82px auto; align-items: center; gap: 0.55rem; font-size: 0.8rem; }
.cenarios .num small { font-size: 0.68rem; opacity: 0.8; }
.aplicar { background: rgba(103, 193, 245, 0.1); color: var(--destaque); border: 1px solid rgba(103, 193, 245, 0.25); border-radius: 2px; padding: 0.2rem 0.5rem; font-size: 0.72rem; cursor: pointer; }
.aplicar:hover:not(:disabled) { background: var(--destaque); color: #fff; }
.aplicar:disabled { opacity: 0.4; cursor: not-allowed; }
.coluna { display: flex; flex-direction: column; gap: 1.2rem; min-width: 0; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }
.selo-api { font-size: 0.65rem; font-weight: 700; letter-spacing: 0.1em; padding: 0.1rem 0.4rem; border-radius: 2px; background: var(--verde); color: #1b1b1b; }

.formulario { padding: 1.2rem; display: flex; flex-direction: column; gap: 1rem; }
label, .campo { display: flex; flex-direction: column; gap: 0.4rem; font-size: 0.85rem; color: var(--texto-fraco); }
.campo > span { font-size: 0.85rem; }
.linha { display: grid; grid-template-columns: 1fr 1fr; gap: 0.8rem; }
.chips { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.chip { background: rgba(0, 0, 0, 0.3); color: var(--texto); border: 1px solid #3d4f63; border-radius: 2px; padding: 0.3rem 0.6rem; font-size: 0.78rem; cursor: pointer; }
.chip:hover { border-color: var(--destaque); }
.chip.ativo { background: var(--destaque); border-color: var(--destaque); color: #fff; }
.check { flex-direction: row; align-items: center; gap: 0.5rem; color: var(--texto); }
.slider { padding: 0; accent-color: var(--destaque); box-shadow: none; border: none; background: none; }
.grande { display: flex; justify-content: center; align-items: center; gap: 0.5rem; padding: 0.8rem; font-size: 1rem; letter-spacing: 0.04em; }

.resultado { padding: 1.2rem; }
.vazio, .carregando { text-align: center; color: var(--texto-fraco); padding: 1.5rem 1rem; }
.controle { opacity: 0.4; color: var(--destaque); }
.titulo { display: flex; align-items: center; gap: 0.6rem; }
.titulo .icone { color: var(--destaque); }
.barra { height: 6px; background: #0e141b; border-radius: 3px; overflow: hidden; }
.barra i { display: block; height: 100%; width: 35%; background: linear-gradient(90deg, transparent, var(--destaque), transparent); animation: varre 1s linear infinite; }

.destaque {
  display: flex; flex-direction: column; align-items: center; gap: 0.3rem;
  padding: 1.2rem; margin-bottom: 1.2rem; background: rgba(0, 0, 0, 0.35); border-radius: 3px; border-left: 3px solid;
}
.rotulo { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--texto-fraco); }
.valor { font-size: 2.8rem; line-height: 1; text-shadow: 0 0 18px rgba(0, 0, 0, 0.4); }
.veredito { font-size: 0.9rem; }
.medidor { width: 100%; height: 8px; margin: 0.4rem 0; background: #0e141b; border-radius: 4px; overflow: hidden; }
.medidor i { display: block; height: 100%; transition: width 0.6s ease-out; }
.faixa { font-size: 0.75rem; color: var(--texto-fraco); }

.explica { margin: -0.4rem 0 0.8rem; font-size: 0.75rem; color: var(--texto-fraco); }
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

@keyframes varre { from { transform: translateX(-100%); } to { transform: translateX(300%); } }

@media (max-width: 860px) { .layout, .insights-area { grid-template-columns: 1fr; } }
.chip { display: inline-flex; align-items: center; gap: 0.3rem; }
.rotulo-icone { display: inline-flex; align-items: center; gap: 0.3rem; }
.conversao { display: block; margin-top: 0.25rem; font-size: 0.72rem; color: var(--texto-fraco); }
</style>
