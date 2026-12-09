<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import CapaJogo from '@/componentes/CapaJogo.vue'
import Icone from '@/componentes/Icone.vue'
import { JOGOS_DEMO, rotuloAvaliacao, urlImagem } from '@/servicos/dadosDemo'
import { AGENTES, estado, executarTarefaDemo } from '@/servicos/orquestrador'
import { eventosRecomendacao, recomendarParecidos } from '@/servicos/recomendacao'

const nexus = AGENTES.agente_recomendacao

const busca = ref('')
const termo = ref('')
const generoAtivo = ref(null)
const ordem = ref('relevancia')

const precoFinal = (j) => +(j.preco * (1 - j.desconto / 100)).toFixed(2)
const moeda = (v) => (v === 0 ? 'Gratuito' : `US$ ${v.toFixed(2)}`)
const ROTULO_PLATAFORMA = { win: 'WIN', mac: 'MAC', linux: 'LNX' }

const generos = [...new Set(JOGOS_DEMO.flatMap((j) => j.generos))].sort()

// ---------- Destaques (carrossel) ----------
const destaques = [...JOGOS_DEMO].sort((a, b) => b.avaliacao - a.avaliacao || b.desconto - a.desconto).slice(0, 5)
const indice = ref(0)
const destaque = computed(() => destaques[indice.value])
let timer
const reiniciarTimer = () => {
  clearInterval(timer)
  timer = setInterval(() => { indice.value = (indice.value + 1) % destaques.length }, 6000)
}
const irPara = (i) => {
  indice.value = (i + destaques.length) % destaques.length
  reiniciarTimer()
}
onMounted(reiniciarTimer)
onBeforeUnmount(() => clearInterval(timer))

// ---------- Lista ----------
const jogos = computed(() => {
  const t = termo.value.toLowerCase()
  const lista = JOGOS_DEMO.filter(
    (j) =>
      (!t || j.nome.toLowerCase().includes(t) || j.generos.some((g) => g.toLowerCase().includes(t))) &&
      (!generoAtivo.value || j.generos.includes(generoAtivo.value)),
  )
  const ordenadores = {
    relevancia: () => 0,
    avaliacao: (a, b) => b.avaliacao - a.avaliacao,
    menor_preco: (a, b) => precoFinal(a) - precoFinal(b),
    lancamento: (a, b) => b.ano - a.ano,
    desconto: (a, b) => b.desconto - a.desconto,
  }
  return [...lista].sort(ordenadores[ordem.value])
})

const stats = computed(() => {
  const l = jogos.value
  if (!l.length) return null
  const pagos = l.filter((j) => j.preco > 0)
  return {
    total: l.length,
    precoMedio: pagos.length ? pagos.reduce((s, j) => s + precoFinal(j), 0) / pagos.length : 0,
    avaliacaoMedia: l.reduce((s, j) => s + j.avaliacao, 0) / l.length,
    gratuitos: Math.round((l.filter((j) => j.preco === 0).length / l.length) * 100),
  }
})

// ---------- Recomendações do Nexus ----------
const jogoBase = ref(null)
const recomendados = ref([])
const secaoNexus = ref(null)

async function recomendar(jogo) {
  if (estado.rodando) return
  jogoBase.value = jogo
  recomendados.value = []
  secaoNexus.value?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  const recs = recomendarParecidos(jogo)
  await executarTarefaDemo(`Recomendar parecidos com ${jogo.nome}`, [
    [150, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Jogador abriu um jogo na loja' }],
    ...eventosRecomendacao(jogo, recs),
    [200, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Recomendações enviadas para a tela' }],
  ])
  recomendados.value = recs
}

async function pesquisar() {
  const t = busca.value.trim()
  await executarTarefaDemo(`Buscar jogos: "${t || 'todos'}"`, [
    [150, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Requisição da loja de jogos' }],
    [350, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_dados', detalhe: 'Busca no dataset' }],
    [200, { tipo: 'agente_inicio', agente: 'agente_dados', detalhe: `termo: ${t || '(vazio)'}` }],
    [500, { tipo: 'ferramenta', agente: 'agente_dados', ferramenta: 'buscar_jogos', detalhe: 'consulta no dataset' }],
    [300, { tipo: 'agente_fim', agente: 'agente_dados', detalhe: 'Resultados devolvidos' }],
    [200, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Lista enviada para a tela' }],
  ])
  termo.value = t
}
</script>

<template>
  <section>
    <!-- Barra de busca da loja -->
    <div class="barra-loja">
      <div class="abas">
        <button :class="{ ativa: ordem === 'relevancia' }" @click="ordem = 'relevancia'">Destaques</button>
        <button :class="{ ativa: ordem === 'avaliacao' }" @click="ordem = 'avaliacao'">Mais bem avaliados</button>
        <button :class="{ ativa: ordem === 'desconto' }" @click="ordem = 'desconto'">Ofertas</button>
        <button :class="{ ativa: ordem === 'lancamento' }" @click="ordem = 'lancamento'">Lançamentos</button>
      </div>
      <form class="busca" @submit.prevent="pesquisar">
        <input v-model="busca" placeholder="buscar na loja" />
        <button class="lupa" :disabled="estado.rodando" title="Buscar"><Icone nome="busca" :tamanho="15" :traco="2.5" /></button>
      </form>
    </div>

    <!-- Destaques e recomendados -->
    <div class="titulo-secao"><Icone nome="trofeu" :tamanho="14" /> Destaques e recomendados <span class="selo-demo">DEMO</span></div>
    <div class="carrossel">
      <button class="nav esq" @click="irPara(indice - 1)"><Icone nome="seta-esq" :tamanho="34" /></button>
      <Transition name="troca" mode="out-in">
        <article :key="destaque.id" class="destaque">
          <div class="fundo" :style="{ backgroundImage: `url(${urlImagem(destaque)})` }" />
          <CapaJogo :jogo="destaque" tipo="capsule_616x353" class="principal" />
          <div class="detalhes">
            <button class="btn-parecidos" @click="recomendar(destaque)"><Icone nome="brilho" :tamanho="13" /> Parecidos com este</button>
            <h2>{{ destaque.nome }}</h2>
            <p class="disponivel">Disponível agora</p>
            <div class="tags">
              <span v-for="g in destaque.generos" :key="g" class="tag">{{ g }}</span>
            </div>
            <p class="aval" :style="{ color: rotuloAvaliacao(destaque.avaliacao).cor }">
              {{ rotuloAvaliacao(destaque.avaliacao).texto }} · {{ destaque.avaliacao }}%
            </p>
            <div class="preco grande">
              <span v-if="destaque.desconto" class="desconto">-{{ destaque.desconto }}%</span>
              <div class="valores">
                <s v-if="destaque.desconto">{{ moeda(destaque.preco) }}</s>
                <span>{{ moeda(precoFinal(destaque)) }}</span>
              </div>
            </div>
          </div>
        </article>
      </Transition>
      <button class="nav dir" @click="irPara(indice + 1)"><Icone nome="seta-dir" :tamanho="34" /></button>
    </div>
    <div class="pontos">
      <button v-for="(d, i) in destaques" :key="d.id" :class="{ ativo: i === indice }" @click="irPara(i)" />
    </div>

    <!-- Recomendado pelo Nexus -->
    <section ref="secaoNexus" class="nexus cartao" :style="{ '--cor-nexus': nexus.cor }">
      <header>
        <span class="avatar-nexus"><Icone :nome="nexus.icone" :tamanho="20" /></span>
        <div>
          <h2>Recomendado pelo {{ nexus.nome }}</h2>
          <p v-if="jogoBase">Porque você se interessou por <b>{{ jogoBase.nome }}</b></p>
          <p v-else>Clique em qualquer jogo da loja e o {{ nexus.nome }} indica outros parecidos.</p>
        </div>
        <span class="selo-demo">DEMO</span>
      </header>

      <div v-if="jogoBase && !recomendados.length" class="buscando">
        <span class="spinner" /> {{ nexus.nome }} está analisando seu gosto...
      </div>
      <div v-else-if="recomendados.length" class="recs">
        <article v-for="r in recomendados" :key="r.jogo.id" class="rec" @click="recomendar(r.jogo)">
          <CapaJogo :jogo="r.jogo" />
          <div class="rec-info">
            <strong>{{ r.jogo.nome }}</strong>
            <div class="afinidade">
              <div class="trilho"><i :style="{ width: Math.round(r.score * 100) + '%' }" /></div>
              <span>{{ Math.round(r.score * 100) }}%</span>
            </div>
            <small v-if="r.motivo.length">em comum: {{ r.motivo.join(', ') }}</small>
            <small v-else>preço e avaliação parecidos</small>
          </div>
        </article>
      </div>
    </section>

    <!-- Estatísticas -->
    <div v-if="stats" class="stats">
      <div class="stat cartao"><span><Icone nome="controle" :tamanho="14" /> Jogos</span><strong>{{ stats.total }}</strong></div>
      <div class="stat cartao"><span><Icone nome="etiqueta" :tamanho="14" /> Preço médio (pagos)</span><strong>US$ {{ stats.precoMedio.toFixed(2) }}</strong></div>
      <div class="stat cartao"><span><Icone nome="joinha" :tamanho="14" /> Avaliação média</span><strong>{{ stats.avaliacaoMedia.toFixed(0) }}%</strong></div>
      <div class="stat cartao"><span><Icone nome="presente" :tamanho="14" /> Gratuitos</span><strong>{{ stats.gratuitos }}%</strong></div>
    </div>

    <div class="layout">
      <aside class="filtros cartao">
        <div class="titulo-secao"><Icone nome="filtro" :tamanho="13" /> Gêneros</div>
        <button :class="['filtro', { ativo: !generoAtivo }]" @click="generoAtivo = null">Todos</button>
        <button
          v-for="g in generos" :key="g"
          :class="['filtro', { ativo: generoAtivo === g }]"
          @click="generoAtivo = generoAtivo === g ? null : g"
        >{{ g }}</button>

        <div class="titulo-secao ordem-titulo"><Icone nome="ordenar" :tamanho="13" /> Ordenar por</div>
        <select v-model="ordem">
          <option value="relevancia">Relevância</option>
          <option value="avaliacao">Avaliação</option>
          <option value="menor_preco">Menor preço</option>
          <option value="desconto">Maior desconto</option>
          <option value="lancamento">Lançamento</option>
        </select>
      </aside>

      <div class="grade">
        <p v-if="!jogos.length" class="nada">Nenhum jogo encontrado.</p>
        <article
          v-for="j in jogos" :key="j.id"
          class="jogo" :class="{ selecionado: jogoBase?.id === j.id }"
          :title="`Ver recomendações parecidas com ${j.nome}`"
          @click="recomendar(j)"
        >
          <CapaJogo :jogo="j" />
          <div class="info">
            <h3>{{ j.nome }}</h3>
            <div class="tags">
              <span v-for="g in j.generos" :key="g" class="tag">{{ g }}</span>
            </div>
            <div class="meta">
              <span :style="{ color: rotuloAvaliacao(j.avaliacao).cor }" :title="`${j.avaliacao}% positivas`">
                {{ rotuloAvaliacao(j.avaliacao).texto }}
              </span>
              <span class="plataformas">
                <span v-for="p in j.plataformas" :key="p">{{ ROTULO_PLATAFORMA[p] }}</span>
              </span>
            </div>
            <div class="rodape">
              <span class="ano">{{ j.ano }}</span>
              <div class="preco">
                <span v-if="j.desconto" class="desconto">-{{ j.desconto }}%</span>
                <div class="valores">
                  <s v-if="j.desconto">{{ moeda(j.preco) }}</s>
                  <span>{{ moeda(precoFinal(j)) }}</span>
                </div>
              </div>
            </div>
          </div>
        </article>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* Barra da loja */
.barra-loja {
  display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap;
  background: linear-gradient(90deg, rgba(62, 103, 150, 0.9), rgba(58, 120, 177, 0.4));
  box-shadow: 0 0 6px rgba(0, 0, 0, 0.5); border-radius: 2px; padding: 0 0.3rem 0 0; margin-bottom: 1.8rem;
}
.abas { display: flex; flex-wrap: wrap; }
.abas button { background: none; border: none; color: #e5e5e5; padding: 0.7rem 1rem; cursor: pointer; font-size: 0.85rem; }
.abas button:hover, .abas button.ativa { background: linear-gradient(90deg, rgba(255,255,255,0.15), rgba(255,255,255,0.05)); color: #fff; }
.busca { display: flex; align-items: center; background: #316282; border-radius: 3px; border: 1px solid rgba(0,0,0,0.4); }
.busca input { background: transparent; border: none; box-shadow: none; color: #fff; width: 220px; padding: 0.4rem 0.6rem; }
.busca input::placeholder { color: #0e1c25; font-style: italic; }
.lupa { display: grid; place-items: center; background: linear-gradient(135deg, #67c1f5, #417a9b); border: none; color: #fff; width: 30px; height: 26px; margin: 2px; border-radius: 3px; cursor: pointer; font-size: 1rem; }

/* Carrossel */
.carrossel { position: relative; display: flex; align-items: center; gap: 0.5rem; }
.nav {
  background: linear-gradient(90deg, rgba(0,0,0,0.3), transparent); border: none; color: #fff;
  display: grid; place-items: center; width: 44px; height: 110px; cursor: pointer; border-radius: 3px; flex-shrink: 0;
}
.nav.dir { background: linear-gradient(270deg, rgba(0,0,0,0.3), transparent); }
.nav:hover { background: rgba(255,255,255,0.12); }
.destaque {
  flex: 1; position: relative; display: grid; grid-template-columns: 1.6fr 1fr;
  min-height: 340px; overflow: hidden; border-radius: 3px; box-shadow: 0 0 10px #000;
}
.fundo { position: absolute; inset: -20px; background-size: cover; background-position: center; filter: blur(22px) brightness(0.35); }
.principal { position: relative; aspect-ratio: auto; height: 100%; }
.principal :deep(img) { object-fit: cover; }
.detalhes { position: relative; padding: 1.3rem; display: flex; flex-direction: column; gap: 0.6rem; background: rgba(0,0,0,0.35); }
.detalhes h2 { font-size: 1.6rem; }
.disponivel { margin: 0; color: #fff; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.06em; }
.aval { margin: 0; font-size: 0.85rem; }
.detalhes .preco { margin-top: auto; align-self: flex-start; }
.pontos { display: flex; justify-content: center; gap: 0.35rem; margin: 0.7rem 0 2rem; }
.pontos button { width: 15px; height: 9px; border: none; border-radius: 2px; background: hsla(202, 60%, 100%, 0.2); cursor: pointer; }
.pontos button.ativo { background: hsla(202, 60%, 100%, 0.5); }
.troca-enter-active, .troca-leave-active { transition: opacity 0.35s; }
.troca-enter-from, .troca-leave-to { opacity: 0; }

/* Nexus */
.nexus { padding: 1rem 1.2rem; margin-bottom: 1.5rem; border-left: 3px solid var(--cor-nexus); }
.nexus header { display: flex; align-items: center; gap: 0.8rem; }
.nexus header div { flex: 1; }
.nexus h2 { font-size: 1.1rem; }
.nexus header p { margin: 0.15rem 0 0; font-size: 0.82rem; color: var(--texto-fraco); }
.nexus header b { color: #fff; }
.avatar-nexus {
  width: 38px; height: 38px; display: grid; place-items: center; border-radius: 3px; font-weight: 700; color: #fff;
  background: linear-gradient(135deg, var(--cor-nexus), #0e141b); border: 2px solid var(--cor-nexus);
  box-shadow: 0 0 10px color-mix(in srgb, var(--cor-nexus) 50%, transparent);
}
.buscando { display: flex; align-items: center; gap: 0.6rem; color: var(--texto-fraco); padding: 1.2rem 0 0.3rem; font-size: 0.85rem; }
.spinner { width: 14px; height: 14px; border: 2px solid var(--cor-nexus); border-right-color: transparent; border-radius: 50%; animation: gira 0.7s linear infinite; }
.recs { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 0.8rem; margin-top: 1rem; }
.rec { background: rgba(0, 0, 0, 0.3); border-radius: 3px; overflow: hidden; cursor: pointer; transition: transform 0.15s, box-shadow 0.15s; animation: surge 0.3s ease-out both; }
.rec:nth-child(2) { animation-delay: 0.08s; }
.rec:nth-child(3) { animation-delay: 0.16s; }
.rec:nth-child(4) { animation-delay: 0.24s; }
.rec:hover { transform: translateY(-2px); box-shadow: 0 0 0 1px var(--cor-nexus); }
.rec-info { padding: 0.5rem 0.6rem; display: flex; flex-direction: column; gap: 0.3rem; font-size: 0.8rem; }
.rec-info strong { color: #fff; font-weight: 400; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rec-info small { color: var(--texto-fraco); }
.afinidade { display: flex; align-items: center; gap: 0.5rem; }
.afinidade .trilho { flex: 1; height: 6px; background: #0e141b; border-radius: 3px; overflow: hidden; }
.afinidade i { display: block; height: 100%; background: var(--cor-nexus); }
.afinidade span { color: var(--cor-nexus); font-family: Consolas, monospace; font-size: 0.75rem; }
.btn-parecidos {
  align-self: flex-start; background: rgba(255, 143, 77, 0.15); color: #ff8f4d; border: 1px solid rgba(255, 143, 77, 0.4);
  border-radius: 2px; padding: 0.25rem 0.6rem; font-size: 0.75rem; cursor: pointer;
  display: inline-flex; align-items: center; gap: 0.35rem;
}
.btn-parecidos:hover { background: #ff8f4d; color: #fff; }
.jogo.selecionado { box-shadow: 0 0 0 2px #ff8f4d; }
@keyframes gira { to { transform: rotate(360deg); } }
@keyframes surge { from { opacity: 0; transform: translateY(6px); } }

/* Estatísticas */
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0.8rem; margin-bottom: 1.5rem; }
.stat { padding: 0.9rem 1rem; display: flex; flex-direction: column; gap: 0.3rem; }
.stat span { display: flex; align-items: center; gap: 0.4rem; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--texto-fraco); }
.stat strong { font-size: 1.6rem; font-weight: 400; color: #fff; }

/* Lista */
.layout { display: grid; grid-template-columns: 200px 1fr; gap: 1.5rem; align-items: start; }
.filtros { padding: 1rem; display: flex; flex-direction: column; gap: 0.2rem; position: sticky; top: 80px; }
.filtro { text-align: left; background: none; border: none; color: var(--texto); padding: 0.35rem 0.5rem; border-radius: 2px; cursor: pointer; font-size: 0.85rem; }
.filtro:hover { background: rgba(102, 192, 244, 0.1); color: #fff; }
.filtro.ativo { background: var(--destaque); color: #fff; }
.ordem-titulo { margin-top: 1rem; }

.grade { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 1rem; }
.nada { color: var(--texto-fraco); }
.jogo { background: rgba(0, 0, 0, 0.25); border-radius: 3px; overflow: hidden; transition: transform 0.15s, box-shadow 0.15s; cursor: pointer; }
.jogo:hover { transform: translateY(-3px) scale(1.01); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--destaque); }
.info { padding: 0.7rem 0.8rem; display: flex; flex-direction: column; gap: 0.45rem; }
.info h3 { font-size: 1rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tags { display: flex; gap: 0.3rem; flex-wrap: wrap; }
.meta { display: flex; justify-content: space-between; font-size: 0.78rem; }
.plataformas { display: flex; gap: 0.25rem; color: var(--texto-fraco); font-size: 0.62rem; font-weight: 700; }
.plataformas span { border: 1px solid #3d4f63; border-radius: 2px; padding: 0 0.25rem; }
.rodape { display: flex; justify-content: space-between; align-items: center; }
.ano { font-size: 0.75rem; color: var(--texto-fraco); }

.preco { display: flex; align-items: stretch; background: rgba(0, 0, 0, 0.3); border-radius: 2px; overflow: hidden; }
.desconto { background: #4c6b22; color: #beee11; font-weight: 700; padding: 0 0.4rem; display: flex; align-items: center; }
.valores { display: flex; flex-direction: column; align-items: flex-end; padding: 0.2rem 0.5rem; line-height: 1.1; }
.valores s { font-size: 0.68rem; color: #738895; }
.valores span { color: #beee11; font-size: 0.85rem; }
.preco.grande .desconto { font-size: 1.4rem; padding: 0 0.6rem; }
.preco.grande .valores span { font-size: 1.05rem; }

@media (max-width: 860px) {
  .destaque { grid-template-columns: 1fr; }
  .principal { aspect-ratio: 616 / 353; height: auto; }
  .nav { display: none; }
}
@media (max-width: 760px) {
  .layout { grid-template-columns: 1fr; }
  .filtros { position: static; flex-direction: row; flex-wrap: wrap; }
  .busca input { width: 100%; }
}
</style>
