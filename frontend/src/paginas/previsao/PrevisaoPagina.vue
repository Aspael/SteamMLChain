<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import ChatAgentes from '@/componentes/ChatAgentes.vue'
import Icone from '@/componentes/Icone.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import { preverAvaliacao } from '@/servicos/api'
import { PLATAFORMAS as INFO_PLATAFORMAS, iconeGenero } from '@/servicos/catalogo'
import { GENEROS } from '@/servicos/dadosDemo'
import { emReal, formatarCotacao, moeda } from '@/servicos/moeda'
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
const precoCampo = computed({
  get: () => (emReal() ? Math.round(entrada.preco * moeda.cotacao.usd_brl * 100) / 100 : entrada.preco),
  set: (v) => {
    const n = Number(v) || 0
    entrada.preco = emReal() ? Math.round((n / moeda.cotacao.usd_brl) * 100) / 100 : n
  },
})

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
  aviso.value = ''
  const corpo = corpoDaRequisicao()
  const titulo = `Prever avaliação: ${entrada.nome || 'jogo sem nome'}`
  try {
    const r = await preverAvaliacao(corpo)
    modo.value = 'api'
    await reproduzirPassosDaApi(titulo, r.passos)
    resultado.value = r
  } catch (erro) {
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
  }
}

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
    <h1 class="titulo">
      <Icone nome="grafico" :tamanho="26" /> Previsão de avaliação
      <span v-if="modo === 'demo'" class="selo-demo">DEMO</span>
      <span v-else-if="modo === 'api'" class="selo-api">MODELO REAL</span>
    </h1>
    <p class="sub">
      Descreva um jogo e o <b :style="{ color: oraculo.cor }">{{ oraculo.nome }}</b> usa o modelo de ML para estimar
      a <b>chance de ele ser bem avaliado</b> na Steam (80% ou mais de avaliações positivas).
      Ao lado, o <b>orquestrador</b> mostra cada passo até o resultado.
    </p>
    <p v-if="origem" class="origem">
      <Icone nome="info" :tamanho="14" /> Formulário preenchido a partir de <b>{{ origem }}</b>. Ajuste o que quiser e clique em Prever avaliação.
    </p>

    <div class="layout">
      <form class="formulario cartao" @submit.prevent="prever">
        <div class="titulo-secao"><Icone nome="controle" :tamanho="14" /> Seu jogo</div>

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
            ><Icone :nome="iconeGenero(g)" :tamanho="13" /> {{ g }}</button>
          </div>
        </div>

        <div class="campo">
          <span>Plataformas</span>
          <div class="chips">
            <button
              v-for="p in PLATAFORMAS" :key="p.id" type="button"
              :class="['chip', { ativo: entrada.plataformas.includes(p.id) }]"
              @click="alternar(entrada.plataformas, p.id)"
            ><Icone :nome="p.icone" :tamanho="13" /> {{ p.nome }}</button>
          </div>
        </div>

        <div class="linha">
          <label>
            <span class="rotulo-icone"><Icone :nome="emReal() ? 'cedula' : 'dolar'" :tamanho="13" /> Preço ({{ emReal() ? 'R$' : 'US$' }})</span>
            <input v-model.number="precoCampo" type="number" min="0" :max="emReal() ? 6000 : 1000" step="0.01" />
            <small v-if="emReal()" class="conversao">= US$ {{ entrada.preco.toFixed(2) }} para o modelo · {{ formatarCotacao() }}</small>
          </label>
          <label><span class="rotulo-icone"><Icone nome="calendario" :tamanho="13" /> Ano de lançamento</span>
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

        <button class="btn btn-verde grande" :disabled="estado.rodando || !entrada.generos.length || !entrada.plataformas.length">
          <Icone :nome="estado.rodando ? 'chip' : 'play'" :tamanho="16" />
          {{ estado.rodando ? 'Calculando...' : 'Prever avaliação' }}
        </button>
      </form>

      <div class="coluna">
        <div class="resultado cartao">
          <div class="titulo-secao"><Icone nome="alvo" :tamanho="14" /> Resultado</div>

          <p v-if="aviso" class="aviso"><Icone nome="info" :tamanho="14" /> {{ aviso }}</p>

          <div v-if="estado.rodando && !resultado" class="carregando">
            <div class="barra"><i /></div>
            <p>O {{ oraculo.nome }} está processando...</p>
          </div>

          <div v-else-if="!resultado" class="vazio">
            <div class="controle"><Icone nome="controle" :tamanho="56" :traco="1.5" /></div>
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

            <div class="titulo-secao"><Icone nome="ordenar" :tamanho="14" /> O que mais pesou</div>
            <p class="explica">Pontos percentuais que cada característica soma ou tira, comparado a um jogo típico do dataset.</p>
            <ul class="fatores">
              <li v-for="f in resultado.fatores" :key="f.nome">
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
              <Icone nome="chip" :tamanho="13" />
              Modelo: {{ resultado.modelo?.nome }}
              <template v-if="roc"> · ROC AUC {{ roc.toFixed(3) }} na validação</template>
              · estimativa estatística, não garantia.
            </p>
          </template>
        </div>

        <OrquestradorPainel />
      </div>
    </div>

    <!-- Chat com os agentes: fica só nesta página -->
    <ChatAgentes />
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

@media (max-width: 860px) { .layout { grid-template-columns: 1fr; } }
.chip { display: inline-flex; align-items: center; gap: 0.3rem; }
.rotulo-icone { display: inline-flex; align-items: center; gap: 0.3rem; }
.conversao { display: block; margin-top: 0.25rem; font-size: 0.72rem; color: var(--texto-fraco); }
</style>
