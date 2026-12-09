<script setup>
import { reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { GENEROS } from '@/servicos/dadosDemo'
import Icone from '@/componentes/Icone.vue'
import OrquestradorPainel from '@/componentes/OrquestradorPainel.vue'
import { AGENTES, estado, executarTarefaDemo } from '@/servicos/orquestrador'

const oraculo = AGENTES.agente_modelo

const entrada = reactive({
  nome: '',
  generos: ['RPG'],
  plataformas: ['win'],
  ano: 2025,
  idadeMinima: 0,
  conquistas: 30,
  multiplayer: false,
})
const resultado = ref(null)

// Preenchimento vindo da ficha de um jogo em "Explorar jogos" (?nome=&generos=&plataformas=&ano=)
const route = useRoute()
const origem = ref(null)
if (route.query.generos) {
  const q = route.query
  entrada.nome = q.nome ?? ''
  entrada.generos = String(q.generos).split(',').filter((g) => GENEROS.includes(g))
  entrada.plataformas = q.plataformas ? String(q.plataformas).split(',') : ['win']
  if (q.ano) entrada.ano = Number(q.ano)
  origem.value = entrada.nome
}

const PLATAFORMAS = [
  { id: 'win', nome: 'Windows' },
  { id: 'mac', nome: 'macOS' },
  { id: 'linux', nome: 'Linux' },
]

function alternar(lista, valor) {
  const i = lista.indexOf(valor)
  i >= 0 ? lista.splice(i, 1) : lista.push(valor)
}

// Cálculo fictício só para a tela funcionar. Trocar por api.post('/previsao', entrada).
function previsaoDemo(e) {
  const pesoGenero = { RPG: 9, Estratégia: 6, Ação: 7, Aventura: 5, Simulação: 6, Indie: -6, Terror: 1, Corrida: 4, Puzzle: -5, Esporte: 5, 'Free to Play': -20 }
  const fatores = [
    { nome: 'Gêneros', valor: e.generos.reduce((s, g) => s + (pesoGenero[g] ?? 0), 0) },
    { nome: 'Plataformas', valor: (e.plataformas.length - 1) * 2.5 },
    { nome: 'Conquistas', valor: Math.min(e.conquistas, 100) * 0.05 },
    { nome: 'Multiplayer', valor: e.multiplayer ? 4 : 0 },
    { nome: 'Classificação etária', valor: e.idadeMinima >= 17 ? 3 : 0 },
    { nome: 'Ano de lançamento', valor: (e.ano - 2020) * 0.6 },
  ]
  const valor = Math.max(0, 9.99 + fatores.reduce((s, f) => s + f.valor, 0))
  return { valor, minimo: valor * 0.82, maximo: valor * 1.18, confianca: 0.78, fatores }
}

async function prever() {
  resultado.value = null
  const r = previsaoDemo(entrada)
  await executarTarefaDemo(`Prever preço: ${entrada.nome || 'jogo sem nome'}`, [
    [150, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Requisição da página de previsão' }],
    [350, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_modelo', detalhe: 'Pedido de previsão' }],
    [250, { tipo: 'agente_inicio', agente: 'agente_modelo', detalhe: 'Carregando o modelo campeão' }],
    [600, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'preparar_features', detalhe: `${entrada.generos.length} gêneros · ${entrada.plataformas.length} plataformas` }],
    [700, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever', detalhe: `US$ ${r.valor.toFixed(2)}` }],
    [300, { tipo: 'agente_fim', agente: 'agente_modelo', detalhe: 'Previsão pronta' }],
    [200, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Resultado enviado para a tela' }],
  ])
  resultado.value = r
}

const maiorFator = () => Math.max(...resultado.value.fatores.map((f) => Math.abs(f.valor)), 1)
</script>

<template>
  <section>
    <h1 class="titulo"><Icone nome="grafico" :tamanho="26" /> Previsão de preço <span class="selo-demo">DEMO</span></h1>
    <p class="sub">
      Descreva um jogo e o <b :style="{ color: oraculo.cor }">{{ oraculo.nome }}</b> (agente do modelo de ML) estima quanto ele deveria custar.
      Ao lado, o <b>orquestrador</b> mostra em tempo real qual agente foi chamado e cada passo até o resultado.
    </p>
    <p v-if="origem" class="origem">
      <Icone nome="info" :tamanho="14" /> Formulário preenchido a partir de <b>{{ origem }}</b>. Ajuste o que quiser e clique em Prever preço.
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
          <label>Ano de lançamento
            <input v-model.number="entrada.ano" type="number" min="2000" max="2030" />
          </label>
          <label>Idade mínima
            <select v-model.number="entrada.idadeMinima">
              <option :value="0">Livre</option>
              <option :value="10">10+</option>
              <option :value="13">13+</option>
              <option :value="17">17+</option>
            </select>
          </label>
        </div>

        <label>Conquistas: <b>{{ entrada.conquistas }}</b>
          <input v-model.number="entrada.conquistas" type="range" min="0" max="150" class="slider" />
        </label>

        <label class="check">
          <input v-model="entrada.multiplayer" type="checkbox" /> Possui multiplayer
        </label>

        <button class="btn btn-verde grande" :disabled="estado.rodando || !entrada.generos.length || !entrada.plataformas.length">
          <Icone :nome="estado.rodando ? 'chip' : 'play'" :tamanho="16" />
          {{ estado.rodando ? 'Calculando...' : 'Prever preço' }}
        </button>
      </form>

      <div class="coluna">
      <div class="resultado cartao">
        <div class="titulo-secao"><Icone nome="alvo" :tamanho="14" /> Resultado</div>

        <div v-if="estado.rodando && !resultado" class="carregando">
          <div class="barra"><i /></div>
          <p>O {{ oraculo.nome }} está processando...</p>
        </div>

        <div v-else-if="!resultado" class="vazio">
          <div class="controle"><Icone nome="controle" :tamanho="56" :traco="1.5" /></div>
          <p>Preencha o formulário e clique em <b>Prever preço</b>.</p>
        </div>

        <template v-else>
          <div class="destaque">
            <span class="rotulo">Preço estimado</span>
            <span class="valor">US$ {{ resultado.valor.toFixed(2) }}</span>
            <span class="faixa">faixa provável: US$ {{ resultado.minimo.toFixed(2) }} – {{ resultado.maximo.toFixed(2) }}</span>
          </div>

          <div class="confianca">
            <span>Confiança</span>
            <div class="medidor"><i :style="{ width: resultado.confianca * 100 + '%' }" /></div>
            <b>{{ Math.round(resultado.confianca * 100) }}%</b>
          </div>

          <div class="titulo-secao"><Icone nome="ordenar" :tamanho="14" /> O que mais pesou</div>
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
        </template>
      </div>

      <OrquestradorPainel />
      </div>
    </div>
  </section>
</template>

<style scoped>
.sub { color: var(--texto-fraco); line-height: 1.5; max-width: 760px; margin: 0.4rem 0 1.2rem; }
.sub b { color: var(--texto); }
.origem {
  display: flex; align-items: center; gap: 0.5rem; margin: 0 0 1.2rem; padding: 0.55rem 0.8rem; font-size: 0.85rem;
  background: rgba(102, 192, 244, 0.1); border-left: 3px solid var(--destaque); border-radius: 2px;
}
.origem b { color: #fff; }
.coluna { display: flex; flex-direction: column; gap: 1.2rem; min-width: 0; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; align-items: start; }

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
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 1.2rem;
  margin-bottom: 1.2rem;
  background: rgba(0, 0, 0, 0.35);
  border-radius: 3px;
  border-left: 3px solid var(--verde);
}
.rotulo { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--texto-fraco); }
.valor { font-size: 2.6rem; color: #beee11; text-shadow: 0 0 18px rgba(164, 208, 7, 0.35); }
.faixa { font-size: 0.8rem; color: var(--texto-fraco); }

.confianca { display: flex; align-items: center; gap: 0.7rem; font-size: 0.85rem; margin-bottom: 1.4rem; }
.medidor { flex: 1; height: 8px; background: #0e141b; border-radius: 4px; overflow: hidden; }
.medidor i { display: block; height: 100%; background: linear-gradient(90deg, var(--destaque-escuro), var(--destaque)); }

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

@keyframes varre { from { transform: translateX(-100%); } to { transform: translateX(300%); } }

@media (max-width: 860px) { .layout { grid-template-columns: 1fr; } }
</style>
