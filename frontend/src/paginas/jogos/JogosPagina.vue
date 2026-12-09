<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import CapaJogo from '@/componentes/CapaJogo.vue'
import Icone from '@/componentes/Icone.vue'
import { jogosApi } from '@/servicos/api'
import { JOGOS_DEMO, rotuloAvaliacao } from '@/servicos/dadosDemo'
import { AGENTES } from '@/servicos/orquestrador'
import { recomendarParecidos } from '@/servicos/recomendacao'

const router = useRouter()
const nexus = AGENTES.agente_recomendacao
const POR_PAGINA = 48

const busca = ref('')
const genero = ref('')
const ordem = ref('avaliacao')
const selecionado = ref(null)

// 'carregando' -> 'api' (dados reais do backend) ou 'demo' (API fora do ar: 12 jogos de exemplo)
const modo = ref('carregando')
const carregando = ref(false)
const respostaApi = ref(null)
const generos = ref([...new Set(JOGOS_DEMO.flatMap((j) => j.generos))].sort())

const moeda = (v) => (v === 0 ? 'Gratuito' : `US$ ${v.toFixed(2)}`)
const PLATAFORMAS = { win: 'Windows', mac: 'macOS', linux: 'Linux' }

// ---------- Modo DEMO (filtra os dados de exemplo no navegador) ----------
function filtrarDemo() {
  const t = busca.value.trim().toLowerCase()
  const lista = JOGOS_DEMO.filter(
    (j) => (!t || j.nome.toLowerCase().includes(t)) && (!genero.value || j.generos.includes(genero.value)),
  )
  const ordenadores = {
    avaliacao: (a, b) => b.avaliacao - a.avaliacao,
    menor_preco: (a, b) => a.preco - b.preco,
    maior_preco: (a, b) => b.preco - a.preco,
    recentes: (a, b) => b.ano - a.ano,
  }
  return [...lista].sort(ordenadores[ordem.value])
}

function resumoDemo(l) {
  const pagos = l.filter((j) => j.preco > 0)
  return {
    total: l.length,
    precoMedio: pagos.length ? pagos.reduce((s, j) => s + j.preco, 0) / pagos.length : 0,
    avaliacaoMedia: l.length ? l.reduce((s, j) => s + j.avaliacao, 0) / l.length : 0,
    gratuitos: l.filter((j) => j.preco === 0).length,
  }
}

// ---------- Dados exibidos ----------
const jogos = computed(() => (modo.value === 'api' ? respostaApi.value?.jogos ?? [] : filtrarDemo()))

const resumo = computed(() => {
  if (modo.value !== 'api') return jogos.value.length ? resumoDemo(jogos.value) : null
  const r = respostaApi.value?.resumo
  if (!r || !r.total) return null
  return { total: r.total, precoMedio: r.preco_medio, avaliacaoMedia: r.avaliacao_media, gratuitos: r.gratuitos }
})

async function carregar() {
  carregando.value = true
  try {
    respostaApi.value = await jogosApi.listar({ busca: busca.value, genero: genero.value, ordem: ordem.value, limite: POR_PAGINA })
    modo.value = 'api'
  } catch {
    modo.value = 'demo'
  } finally {
    carregando.value = false
  }
}

let atraso
watch([busca, genero, ordem], () => {
  clearTimeout(atraso)
  atraso = setTimeout(carregar, 300)
})

onMounted(async () => {
  await carregar()
  if (modo.value === 'api') generos.value = await jogosApi.generos().catch(() => generos.value)
})

// ---------- Ficha: jogos parecidos (Nexus) ----------
const parecidos = ref([])
watch(selecionado, async (jogo) => {
  parecidos.value = []
  if (!jogo) return
  if (modo.value === 'api') {
    try {
      parecidos.value = await jogosApi.parecidos(jogo.id)
      return
    } catch {
      /* cai para a versão local abaixo */
    }
  }
  parecidos.value = recomendarParecidos(jogo)
})

function limparFiltros() {
  busca.value = ''
  genero.value = ''
}

function preverParecido(j) {
  router.push({
    path: '/previsao',
    query: {
      nome: `Parecido com ${j.nome}`,
      generos: j.generos.join(','),
      plataformas: j.plataformas.join(','),
      ano: j.ano,
      preco: j.preco,
    },
  })
}
</script>

<template>
  <section>
    <!-- Para que serve esta página -->
    <header class="intro">
      <div>
        <h1>
          <Icone nome="banco" :tamanho="26" /> Explorar jogos
          <span v-if="modo === 'demo'" class="selo-demo" title="API fora do ar: mostrando 12 jogos de exemplo">DEMO</span>
          <span v-else-if="modo === 'api'" class="selo-api">DADOS REAIS</span>
        </h1>
        <p>
          Aqui você consulta os <b>{{ modo === 'api' ? '55 mil' : '' }} jogos do dataset que o modelo de previsão usa</b>.
          Filtre, veja os números do grupo filtrado e clique em um jogo para ver detalhes,
          jogos parecidos e simular a avaliação de um jogo assim.
        </p>
      </div>
      <ol class="passos-uso">
        <li><span>1</span><Icone nome="filtro" :tamanho="16" /> Filtre por nome ou gênero</li>
        <li><span>2</span><Icone nome="grafico" :tamanho="16" /> Compare os números</li>
        <li><span>3</span><Icone nome="controle" :tamanho="16" /> Clique em um jogo</li>
      </ol>
    </header>

    <!-- Filtros -->
    <div class="filtros cartao">
      <label class="campo-busca">
        <Icone nome="busca" :tamanho="16" />
        <input v-model="busca" placeholder="Nome do jogo..." />
      </label>
      <select v-model="genero">
        <option value="">Todos os gêneros</option>
        <option v-for="g in generos" :key="g" :value="g">{{ g }}</option>
      </select>
      <select v-model="ordem">
        <option value="avaliacao">Mais bem avaliados</option>
        <option value="menor_preco">Menor preço</option>
        <option value="maior_preco">Maior preço</option>
        <option value="recentes">Mais recentes</option>
      </select>
      <button v-if="busca || genero" class="btn btn-escuro" @click="limparFiltros">Limpar</button>
    </div>

    <!-- Resumo do grupo filtrado -->
    <div v-if="resumo" class="resumo">
      <div class="stat cartao"><span><Icone nome="controle" :tamanho="14" /> Jogos encontrados</span><strong>{{ resumo.total.toLocaleString('pt-BR') }}</strong></div>
      <div class="stat cartao"><span><Icone nome="etiqueta" :tamanho="14" /> Preço médio</span><strong>US$ {{ resumo.precoMedio.toFixed(2) }}</strong><small>só jogos pagos</small></div>
      <div class="stat cartao"><span><Icone nome="joinha" :tamanho="14" /> Avaliação média</span><strong>{{ resumo.avaliacaoMedia.toFixed(0) }}%</strong><small>avaliações positivas</small></div>
      <div class="stat cartao"><span><Icone nome="presente" :tamanho="14" /> Gratuitos</span><strong>{{ resumo.gratuitos.toLocaleString('pt-BR') }}</strong></div>
    </div>

    <!-- Lista -->
    <p v-if="modo === 'carregando'" class="nada">Carregando jogos da API... (no plano gratuito do Render a primeira resposta pode demorar)</p>
    <p v-else-if="!jogos.length" class="nada">Nenhum jogo encontrado com esses filtros.</p>
    <p v-else-if="resumo && resumo.total > jogos.length" class="mostrando">
      Mostrando os {{ jogos.length }} primeiros de {{ resumo.total.toLocaleString('pt-BR') }} jogos. Use os filtros para refinar.
    </p>
    <div class="grade" :class="{ atualizando: carregando && modo === 'api' }">
      <article
        v-for="j in jogos" :key="j.id"
        class="jogo" :class="{ ativo: selecionado?.id === j.id }"
        @click="selecionado = j"
      >
        <CapaJogo :jogo="j" />
        <div class="info">
          <h3>{{ j.nome }}</h3>
          <div class="tags"><span v-for="g in j.generos" :key="g" class="tag">{{ g }}</span></div>
          <div class="numeros">
            <span class="preco">{{ moeda(j.preco) }}</span>
            <span class="nota" :title="rotuloAvaliacao(j.avaliacao).texto">
              <Icone nome="joinha" :tamanho="13" /> {{ j.avaliacao }}%
            </span>
          </div>
        </div>
      </article>
    </div>

    <!-- Ficha do jogo -->
    <Transition name="ficha">
      <div v-if="selecionado" class="fundo-ficha" @click.self="selecionado = null">
        <aside class="ficha">
          <button class="fechar" title="Fechar" @click="selecionado = null"><Icone nome="x" :tamanho="18" /></button>
          <CapaJogo :jogo="selecionado" />

          <div class="ficha-corpo">
            <h2>{{ selecionado.nome }}</h2>
            <div class="tags"><span v-for="g in selecionado.generos" :key="g" class="tag">{{ g }}</span></div>

            <dl class="dados">
              <div><dt><Icone nome="etiqueta" :tamanho="13" /> Preço</dt><dd>{{ moeda(selecionado.preco) }}</dd></div>
              <div><dt><Icone nome="calendario" :tamanho="13" /> Lançamento</dt><dd>{{ selecionado.ano }}</dd></div>
              <div><dt><Icone nome="monitor" :tamanho="13" /> Plataformas</dt><dd>{{ selecionado.plataformas.map((p) => PLATAFORMAS[p]).join(', ') }}</dd></div>
              <div>
                <dt><Icone nome="joinha" :tamanho="13" /> Avaliação</dt>
                <dd :style="{ color: rotuloAvaliacao(selecionado.avaliacao).cor }">
                  {{ selecionado.avaliacao }}% · {{ rotuloAvaliacao(selecionado.avaliacao).texto }}
                </dd>
              </div>
            </dl>

            <button class="btn btn-verde prever" @click="preverParecido(selecionado)">
              <Icone nome="grafico" :tamanho="16" /> Prever avaliação de um jogo assim
            </button>

            <div class="titulo-secao parecidos-titulo" :style="{ color: nexus.cor }">
              <Icone :nome="nexus.icone" :tamanho="14" /> Jogos parecidos · sugeridos pelo {{ nexus.nome }}
            </div>
            <ul class="parecidos">
              <li v-for="r in parecidos" :key="r.jogo.id" @click="selecionado = r.jogo">
                <CapaJogo :jogo="r.jogo" class="mini-capa" />
                <div class="p-info">
                  <strong>{{ r.jogo.nome }}</strong>
                  <small>{{ r.motivo.length ? `em comum: ${r.motivo.join(', ')}` : 'preço e avaliação parecidos' }}</small>
                </div>
                <span class="afinidade" title="Afinidade">{{ Math.round(r.score * 100) }}%</span>
              </li>
            </ul>
          </div>
        </aside>
      </div>
    </Transition>
  </section>
</template>

<style scoped>
/* Introdução */
.intro { display: flex; justify-content: space-between; align-items: flex-end; gap: 1.5rem; flex-wrap: wrap; margin-bottom: 1.5rem; }
.intro > div { flex: 1; min-width: 300px; }
.intro h1 { display: flex; align-items: center; gap: 0.6rem; }
.intro h1 .icone { color: var(--destaque); }
.intro p { color: var(--texto-fraco); max-width: 640px; line-height: 1.5; margin: 0.5rem 0 0; }
.intro b { color: var(--texto); font-weight: 600; }
.passos-uso { list-style: none; display: flex; gap: 0.5rem; margin: 0; padding: 0; flex-wrap: wrap; }
.passos-uso li {
  display: flex; align-items: center; gap: 0.45rem; font-size: 0.8rem; padding: 0.45rem 0.7rem;
  background: rgba(0, 0, 0, 0.25); border: 1px solid var(--borda); border-radius: 3px; color: var(--texto);
}
.passos-uso span {
  width: 18px; height: 18px; display: grid; place-items: center; border-radius: 50%;
  background: var(--destaque); color: #0e141b; font-size: 0.7rem; font-weight: 700;
}

/* Filtros */
.filtros { display: flex; gap: 0.6rem; padding: 0.8rem; flex-wrap: wrap; margin-bottom: 1rem; }
.campo-busca { flex: 1; min-width: 220px; display: flex; align-items: center; gap: 0.5rem; background: #10161d; border: 1px solid #000; border-radius: 3px; padding-left: 0.6rem; color: var(--texto-fraco); }
.campo-busca:focus-within { border-color: var(--destaque); }
.campo-busca input { flex: 1; border: none; box-shadow: none; background: transparent; }

/* Resumo */
.resumo { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0.8rem; margin-bottom: 1.5rem; }
.stat { padding: 0.8rem 1rem; display: flex; flex-direction: column; gap: 0.2rem; }
.stat span { display: flex; align-items: center; gap: 0.4rem; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--texto-fraco); }
.stat strong { font-size: 1.5rem; font-weight: 400; color: #fff; }
.stat small { font-size: 0.7rem; color: #5b6875; }

/* Grade */
.nada { color: var(--texto-fraco); text-align: center; padding: 2rem; }
.mostrando { color: var(--texto-fraco); font-size: 0.8rem; margin: 0 0 0.8rem; }
.grade.atualizando { opacity: 0.5; transition: opacity 0.2s; }
.selo-api { font-size: 0.65rem; font-weight: 700; letter-spacing: 0.1em; padding: 0.1rem 0.4rem; border-radius: 2px; background: var(--verde); color: #1b1b1b; }
.grade { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 1rem; }
.jogo { background: rgba(0, 0, 0, 0.25); border-radius: 3px; overflow: hidden; cursor: pointer; transition: transform 0.15s, box-shadow 0.15s; }
.jogo:hover, .jogo.ativo { transform: translateY(-3px); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--destaque); }
.info { padding: 0.7rem 0.8rem; display: flex; flex-direction: column; gap: 0.45rem; }
.info h3 { font-size: 0.98rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tags { display: flex; gap: 0.3rem; flex-wrap: wrap; }
.numeros { display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; }
.preco { color: #beee11; }
.nota { display: flex; align-items: center; gap: 0.3rem; color: var(--destaque); }

/* Ficha */
.fundo-ficha { position: fixed; inset: 0; z-index: 80; background: rgba(0, 0, 0, 0.55); display: flex; justify-content: flex-end; }
.ficha {
  position: relative; width: min(420px, 100%); height: 100%; overflow-y: auto;
  background: linear-gradient(180deg, #1e2a38, #121a23); box-shadow: -8px 0 30px rgba(0, 0, 0, 0.6);
}
.fechar {
  position: absolute; top: 0.6rem; right: 0.6rem; z-index: 2; display: grid; place-items: center;
  width: 32px; height: 32px; border: none; border-radius: 50%; background: rgba(0, 0, 0, 0.6); color: #fff; cursor: pointer;
}
.fechar:hover { background: var(--destaque); }
.ficha-corpo { padding: 1.1rem 1.2rem 2rem; display: flex; flex-direction: column; gap: 0.9rem; }
.ficha-corpo h2 { font-size: 1.4rem; }
.dados { margin: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
.dados div { background: rgba(0, 0, 0, 0.3); border-radius: 3px; padding: 0.5rem 0.6rem; }
.dados div:last-child { grid-column: 1 / -1; }
.dados dt { display: flex; align-items: center; gap: 0.35rem; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--texto-fraco); }
.dados dd { margin: 0.2rem 0 0; color: #fff; }
.prever { display: flex; justify-content: center; align-items: center; gap: 0.5rem; padding: 0.75rem; }
.parecidos-titulo { margin: 0.5rem 0 0; }
.parecidos { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.4rem; }
.parecidos li { display: flex; align-items: center; gap: 0.6rem; padding: 0.35rem; border-radius: 3px; cursor: pointer; background: rgba(0, 0, 0, 0.2); }
.parecidos li:hover { background: rgba(255, 143, 77, 0.12); }
.mini-capa { width: 92px; flex-shrink: 0; border-radius: 2px; }
.p-info { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.p-info strong { font-weight: 400; color: #fff; font-size: 0.85rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.p-info small { color: var(--texto-fraco); font-size: 0.72rem; }
.afinidade { color: #ff8f4d; font-family: Consolas, monospace; font-size: 0.85rem; }

.ficha-enter-active, .ficha-leave-active { transition: opacity 0.2s; }
.ficha-enter-active .ficha, .ficha-leave-active .ficha { transition: transform 0.25s ease-out; }
.ficha-enter-from, .ficha-leave-to { opacity: 0; }
.ficha-enter-from .ficha, .ficha-leave-to .ficha { transform: translateX(100%); }
</style>
