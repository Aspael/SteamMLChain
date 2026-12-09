<script setup>
import { computed, ref } from 'vue'
import { GENEROS, JOGOS_DEMO, capa, rotuloAvaliacao } from '@/servicos/dadosDemo'
import { estado, executarTarefaDemo } from '@/servicos/orquestrador'

const busca = ref('')
const termo = ref('')
const generoAtivo = ref(null)
const ordem = ref('relevancia')

const precoFinal = (j) => +(j.preco * (1 - j.desconto / 100)).toFixed(2)
const moeda = (v) => (v === 0 ? 'Gratuito' : `US$ ${v.toFixed(2)}`)
const iconesPlataforma = { win: 'WIN', mac: 'MAC', linux: 'LNX' }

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

async function pesquisar() {
  const t = busca.value.trim()
  await executarTarefaDemo(`Buscar jogos: "${t || 'todos'}"`, [
    [150, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Requisição da página de jogos' }],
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
    <div class="topo-pagina">
      <h1>Explorar jogos</h1>
      <form class="busca" @submit.prevent="pesquisar">
        <input v-model="busca" placeholder="Buscar por nome ou gênero..." />
        <button class="btn" :disabled="estado.rodando">{{ estado.rodando ? 'Buscando...' : 'Buscar' }}</button>
      </form>
    </div>

    <p class="aviso"><span class="selo-demo">DEMO</span> Dados fictícios até a rota de jogos existir na API.</p>

    <!-- Estatísticas -->
    <div v-if="stats" class="stats">
      <div class="stat cartao"><span>Jogos</span><strong>{{ stats.total }}</strong></div>
      <div class="stat cartao"><span>Preço médio (pagos)</span><strong>US$ {{ stats.precoMedio.toFixed(2) }}</strong></div>
      <div class="stat cartao"><span>Avaliação média</span><strong>{{ stats.avaliacaoMedia.toFixed(0) }}%</strong></div>
      <div class="stat cartao"><span>Gratuitos</span><strong>{{ stats.gratuitos }}%</strong></div>
    </div>

    <div class="layout">
      <!-- Filtros -->
      <aside class="filtros cartao">
        <div class="titulo-secao">Gêneros</div>
        <button :class="['filtro', { ativo: !generoAtivo }]" @click="generoAtivo = null">Todos</button>
        <button
          v-for="g in GENEROS" :key="g"
          :class="['filtro', { ativo: generoAtivo === g }]"
          @click="generoAtivo = generoAtivo === g ? null : g"
        >{{ g }}</button>

        <div class="titulo-secao ordem-titulo">Ordenar por</div>
        <select v-model="ordem">
          <option value="relevancia">Relevância</option>
          <option value="avaliacao">Avaliação</option>
          <option value="menor_preco">Menor preço</option>
          <option value="lancamento">Lançamento</option>
        </select>
      </aside>

      <!-- Grade de jogos -->
      <div class="grade">
        <p v-if="!jogos.length" class="nada">Nenhum jogo encontrado.</p>
        <article v-for="j in jogos" :key="j.id" class="jogo">
          <div class="capsula" :style="{ background: capa(j.nome) }">
            <span>{{ j.nome }}</span>
          </div>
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
                <span v-for="p in j.plataformas" :key="p" :title="p">{{ iconesPlataforma[p] }}</span>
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
.topo-pagina { display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; }
.busca { display: flex; gap: 0.5rem; }
.busca input { width: 300px; }
.aviso { color: var(--texto-fraco); font-size: 0.8rem; display: flex; gap: 0.5rem; align-items: center; margin: 0.8rem 0 1.2rem; }

.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0.8rem; margin-bottom: 1.5rem; }
.stat { padding: 0.9rem 1rem; display: flex; flex-direction: column; gap: 0.3rem; }
.stat span { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--texto-fraco); }
.stat strong { font-size: 1.6rem; font-weight: 400; color: #fff; }

.layout { display: grid; grid-template-columns: 200px 1fr; gap: 1.5rem; align-items: start; }
.filtros { padding: 1rem; display: flex; flex-direction: column; gap: 0.2rem; position: sticky; top: 80px; }
.filtro { text-align: left; background: none; border: none; color: var(--texto); padding: 0.35rem 0.5rem; border-radius: 2px; cursor: pointer; font-size: 0.85rem; }
.filtro:hover { background: rgba(102, 192, 244, 0.1); color: #fff; }
.filtro.ativo { background: var(--destaque); color: #fff; }
.ordem-titulo { margin-top: 1rem; }

.grade { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 1rem; }
.nada { color: var(--texto-fraco); }
.jogo {
  background: rgba(0, 0, 0, 0.25);
  border-radius: 3px;
  overflow: hidden;
  transition: transform 0.15s, box-shadow 0.15s;
  cursor: pointer;
}
.jogo:hover { transform: translateY(-3px) scale(1.01); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--destaque); }
.capsula {
  aspect-ratio: 460 / 215;
  display: flex;
  align-items: flex-end;
  padding: 0.7rem;
  position: relative;
}
.capsula::after { content: ''; position: absolute; inset: 0; background: linear-gradient(transparent 40%, rgba(0, 0, 0, 0.6)); }
.capsula span { position: relative; z-index: 1; font-size: 1.15rem; font-weight: 700; color: #fff; text-transform: uppercase; letter-spacing: 0.04em; text-shadow: 0 2px 6px #000; }
.info { padding: 0.7rem 0.8rem; display: flex; flex-direction: column; gap: 0.45rem; }
.info h3 { font-size: 1rem; }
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

@media (max-width: 760px) {
  .layout { grid-template-columns: 1fr; }
  .filtros { position: static; flex-direction: row; flex-wrap: wrap; }
  .busca input { width: 100%; }
}
</style>
