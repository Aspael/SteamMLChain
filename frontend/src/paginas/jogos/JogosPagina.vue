<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import CapaJogo from '@/componentes/CapaJogo.vue'
import GeneroTag from '@/componentes/GeneroTag.vue'
import Icone from '@/componentes/Icone.vue'
import InfoBotao from '@/componentes/InfoBotao.vue'
import Paginacao from '@/componentes/Paginacao.vue'
import { jogosApi, sobreDados } from '@/servicos/api'
import { PLATAFORMAS, iconeGenero } from '@/servicos/catalogo'
import { JOGOS_DEMO, rotuloAvaliacao } from '@/servicos/dadosDemo'
import { formatarCotacao, formatarPreco, moeda } from '@/servicos/moeda'
import { AGENTES } from '@/servicos/orquestrador'
import { recomendarParecidos } from '@/servicos/recomendacao'

const router = useRouter()
const nexus = AGENTES.agente_recomendacao
const POR_PAGINA = 24

const busca = ref('')
const genero = ref('')
const ordem = ref('avaliacao')
const pagina = ref(1)
const selecionado = ref(null)

// 'carregando' -> 'api' (dados reais do backend) ou 'demo' (API fora do ar: 12 jogos de exemplo)
const modo = ref('carregando')
const carregando = ref(false)
const respostaApi = ref(null)
const sobre = ref(null)
const generos = ref([...new Set(JOGOS_DEMO.flatMap((j) => j.generos))].sort())
const topoLista = ref(null)

// ---------- Modo DEMO (filtra os dados de exemplo no navegador) ----------
const filtradosDemo = computed(() => {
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
})

// ---------- Dados exibidos ----------
const totalJogos = computed(() => (modo.value === 'api' ? respostaApi.value?.total ?? 0 : filtradosDemo.value.length))
const totalPaginas = computed(() => Math.max(1, Math.ceil(totalJogos.value / POR_PAGINA)))

const jogos = computed(() => {
  if (modo.value === 'api') return respostaApi.value?.jogos ?? []
  const inicio = (pagina.value - 1) * POR_PAGINA
  return filtradosDemo.value.slice(inicio, inicio + POR_PAGINA)
})

const resumo = computed(() => {
  if (modo.value === 'api') {
    const r = respostaApi.value?.resumo
    return r?.total ? { total: r.total, precoMedio: r.preco_medio, avaliacaoMedia: r.avaliacao_media, gratuitos: r.gratuitos } : null
  }
  const l = filtradosDemo.value
  if (!l.length) return null
  const pagos = l.filter((j) => j.preco > 0)
  return {
    total: l.length,
    precoMedio: pagos.length ? pagos.reduce((s, j) => s + j.preco, 0) / pagos.length : 0,
    avaliacaoMedia: l.reduce((s, j) => s + j.avaliacao, 0) / l.length,
    gratuitos: l.filter((j) => j.preco === 0).length,
  }
})

async function carregar() {
  carregando.value = true
  try {
    respostaApi.value = await jogosApi.listar({
      busca: busca.value,
      genero: genero.value,
      ordem: ordem.value,
      limite: POR_PAGINA,
      offset: (pagina.value - 1) * POR_PAGINA,
    })
    modo.value = 'api'
  } catch {
    modo.value = 'demo'
  } finally {
    carregando.value = false
  }
}

// Filtro novo: volta para a página 1 (com um pequeno atraso enquanto digita).
let atraso
watch([busca, genero, ordem], () => {
  clearTimeout(atraso)
  atraso = setTimeout(() => {
    if (pagina.value !== 1) pagina.value = 1
    else carregar()
  }, 300)
})

watch(pagina, () => {
  if (modo.value !== 'demo') carregar()
  topoLista.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
})

onMounted(async () => {
  await carregar()
  if (modo.value === 'api') {
    generos.value = await jogosApi.generos().catch(() => generos.value)
    sobre.value = await sobreDados().catch(() => null)
  }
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
    path: '/ferramentas/previsao',
    query: {
      nome: `Parecido com ${j.nome}`,
      generos: j.generos.join(','),
      plataformas: j.plataformas.join(','),
      ano: j.ano,
      preco: j.preco,
    },
  })
}

const fmt = (n) => Number(n).toLocaleString('pt-BR')
const ds = computed(() => sobre.value?.dataset)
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
          <InfoBotao v-if="modo !== 'carregando'" titulo="De onde vêm esses dados?">
            <template v-if="modo === 'api'">
              <p>
                São <b>{{ ds ? fmt(ds.total) : '55.769' }} jogos da Steam</b> lançados entre
                <b>{{ ds?.ano_min ?? 1997 }} e {{ ds?.ano_max ?? 2025 }}</b>, do dataset do projeto
                ML-STEAMCOST (release {{ ds?.release?.split('@')[1] ?? 'v1.1.0' }}), o mesmo usado para treinar o modelo.
              </p>
              <p>Para entrar no dataset, o jogo precisou:</p>
              <ul>
                <li>ter pelo menos <b>{{ ds?.min_avaliacoes ?? 10 }} avaliações</b> de jogadores;</li>
                <li>não ser demo, playtest, beta ou teste;</li>
                <li>não ser só software (ferramentas, utilitários).</li>
              </ul>
              <p v-if="ds?.filtros?.length">
                Do arquivo bruto ({{ fmt(ds.filtros[0].restantes + ds.filtros[0].removidos) }} itens),
                {{ fmt(ds.filtros.at(-1).removidos) }} saíram só por ter poucas avaliações.
              </p>
              <p>
                <b>Avaliação</b> = % de avaliações positivas. <b>Preço</b> = preço em dólar na data da coleta<template v-if="moeda.cotacao">, convertido para real pela cotação de hoje ({{ formatarCotacao() }})</template>.
              </p>
              <p>
                <b>Como chega aqui:</b> a API (no Render) baixa o arquivo da release ao iniciar, guarda na memória e
                responde às buscas desta página. Nada é inventado: são os números do arquivo.
              </p>
            </template>
            <template v-else>
              <p>A API está fora do ar, então você está vendo <b>12 jogos de exemplo</b> com preços e notas ilustrativos.</p>
              <p>Com a API no ar, esta página mostra os ~55 mil jogos reais do dataset.</p>
            </template>
          </InfoBotao>
        </h1>
        <p>
          Consulte os jogos do <b>dataset que o modelo de previsão usa</b>. Filtre, veja os números do grupo
          filtrado e clique em um jogo para ver detalhes, jogos parecidos e simular a avaliação de um jogo assim.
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
      <div class="linha-filtros">
        <label class="campo-busca">
          <Icone nome="busca" :tamanho="16" />
          <input v-model="busca" placeholder="Nome do jogo..." />
        </label>
        <label class="campo-ordem">
          <Icone nome="ordenar" :tamanho="15" />
          <select v-model="ordem">
            <option value="avaliacao">Mais bem avaliados</option>
            <option value="menor_preco">Menor preço</option>
            <option value="maior_preco">Maior preço</option>
            <option value="recentes">Mais recentes</option>
          </select>
        </label>
        <button v-if="busca || genero" class="btn btn-escuro" @click="limparFiltros">
          <Icone nome="x" :tamanho="14" /> Limpar
        </button>
      </div>
      <div class="generos">
        <button :class="['chip-genero', { ativo: !genero }]" @click="genero = ''">
          <Icone nome="controle" :tamanho="14" /> Todos
        </button>
        <button
          v-for="g in generos" :key="g"
          :class="['chip-genero', { ativo: genero === g }]"
          @click="genero = genero === g ? '' : g"
        >
          <Icone :nome="iconeGenero(g)" :tamanho="14" /> {{ g }}
        </button>
      </div>
    </div>

    <!-- Resumo do grupo filtrado -->
    <div v-if="resumo" class="resumo">
      <div class="stat cartao"><span><Icone nome="controle" :tamanho="14" /> Jogos encontrados</span><strong>{{ fmt(resumo.total) }}</strong></div>
      <div class="stat cartao">
        <span><Icone :nome="moeda.atual === 'BRL' && moeda.cotacao ? 'cedula' : 'dolar'" :tamanho="14" /> Preço médio</span>
        <strong>{{ formatarPreco(resumo.precoMedio) }}</strong><small>só jogos pagos</small>
      </div>
      <div class="stat cartao"><span><Icone nome="joinha" :tamanho="14" /> Avaliação média</span><strong>{{ resumo.avaliacaoMedia.toFixed(0) }}%</strong><small>avaliações positivas</small></div>
      <div class="stat cartao"><span><Icone nome="presente" :tamanho="14" /> Gratuitos</span><strong>{{ fmt(resumo.gratuitos) }}</strong></div>
    </div>

    <!-- Lista -->
    <div ref="topoLista" class="topo-lista">
      <p v-if="modo === 'carregando'" class="nada">Carregando jogos da API... (no plano gratuito do Render a primeira resposta pode demorar)</p>
      <p v-else-if="!jogos.length" class="nada">Nenhum jogo encontrado com esses filtros.</p>
      <p v-else class="mostrando">
        Página {{ fmt(pagina) }} de {{ fmt(totalPaginas) }} · {{ fmt(totalJogos) }} jogos
      </p>
    </div>

    <div class="grade" :class="{ atualizando: carregando && modo === 'api' }">
      <article
        v-for="j in jogos" :key="j.id"
        class="jogo" :class="{ ativo: selecionado?.id === j.id }"
        @click="selecionado = j"
      >
        <CapaJogo :jogo="j" />
        <div class="info">
          <h3 :title="j.nome">{{ j.nome }}</h3>
          <div class="tags">
            <GeneroTag v-for="g in j.generos.slice(0, 3)" :key="g" :genero="g" />
            <span v-if="j.generos.length > 3" class="tag mais">+{{ j.generos.length - 3 }}</span>
          </div>
          <div class="numeros">
            <span class="preco">{{ formatarPreco(j.preco) }}</span>
            <span class="plataformas">
              <span v-for="p in j.plataformas" :key="p" :title="PLATAFORMAS[p].nome">
                <Icone :nome="PLATAFORMAS[p].icone" :tamanho="13" />
              </span>
            </span>
            <span class="nota" :title="rotuloAvaliacao(j.avaliacao).texto">
              <Icone nome="joinha" :tamanho="13" /> {{ j.avaliacao }}%
            </span>
          </div>
        </div>
      </article>
    </div>

    <Paginacao v-model:pagina="pagina" :total-paginas="totalPaginas" />

    <!-- Ficha do jogo -->
    <Transition name="ficha">
      <div v-if="selecionado" class="fundo-ficha" @click.self="selecionado = null">
        <aside class="ficha">
          <button class="fechar" title="Fechar" @click="selecionado = null"><Icone nome="x" :tamanho="18" /></button>
          <CapaJogo :jogo="selecionado" />

          <div class="ficha-corpo">
            <h2>{{ selecionado.nome }}</h2>
            <div class="tags"><GeneroTag v-for="g in selecionado.generos" :key="g" :genero="g" /></div>

            <dl class="dados">
              <div>
                <dt><Icone :nome="moeda.atual === 'BRL' && moeda.cotacao ? 'cedula' : 'dolar'" :tamanho="13" /> Preço</dt>
                <dd>
                  {{ formatarPreco(selecionado.preco) }}
                  <small v-if="moeda.atual === 'BRL' && moeda.cotacao && selecionado.preco > 0">(US$ {{ selecionado.preco.toFixed(2) }})</small>
                </dd>
              </div>
              <div><dt><Icone nome="calendario" :tamanho="13" /> Lançamento</dt><dd>{{ selecionado.ano }}</dd></div>
              <div>
                <dt><Icone nome="monitor" :tamanho="13" /> Plataformas</dt>
                <dd class="lista-plataformas">
                  <span v-for="p in selecionado.plataformas" :key="p">
                    <Icone :nome="PLATAFORMAS[p].icone" :tamanho="14" /> {{ PLATAFORMAS[p].nome }}
                  </span>
                </dd>
              </div>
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
              <Icone nome="calculadora" :tamanho="14" /> Jogos parecidos · sugeridos pelo {{ nexus.nome }}
              <InfoBotao titulo="Como o Nexus calcula a afinidade" lado="cima">
                <p>A afinidade (0 a 100%) soma três notas:</p>
                <ul>
                  <li><b>Gêneros e tags em comum (60%)</b>: quantos gêneros/tags os dois jogos compartilham, dividido pelo total dos dois (índice de Jaccard).</li>
                  <li><b>Preço parecido (20%)</b>: nota máxima com o mesmo preço; zera com US$ 60 ou mais de diferença.</li>
                  <li><b>Avaliação parecida (20%)</b>: nota máxima com a mesma % de positivas; zera com 40 pontos ou mais de diferença.</li>
                </ul>
                <p>Ele compara o jogo com todos os {{ modo === 'api' ? '~55 mil' : '12' }} jogos e mostra os 4 com maior afinidade.</p>
              </InfoBotao>
            </div>
            <ul class="parecidos">
              <li v-for="r in parecidos" :key="r.jogo.id" @click="selecionado = r.jogo">
                <CapaJogo :jogo="r.jogo" class="mini-capa" />
                <div class="p-info">
                  <strong>{{ r.jogo.nome }}</strong>
                  <small class="motivo">
                    <template v-if="r.motivo.length">
                      <Icone v-for="g in r.motivo" :key="g" :nome="iconeGenero(g)" :tamanho="11" />
                      em comum: {{ r.motivo.join(', ') }}
                    </template>
                    <template v-else>preço e avaliação parecidos</template>
                  </small>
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
.intro h1 { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
.intro > div > p { color: var(--texto-fraco); max-width: 640px; line-height: 1.5; margin: 0.5rem 0 0; }
.intro > div > p b { color: var(--texto); font-weight: 600; }
.selo-api { font-size: 0.65rem; font-weight: 700; letter-spacing: 0.1em; padding: 0.1rem 0.4rem; border-radius: 2px; background: var(--verde); color: #1b1b1b; }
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
.filtros { display: flex; flex-direction: column; gap: 0.7rem; padding: 0.8rem; margin-bottom: 1rem; }
.linha-filtros { display: flex; gap: 0.6rem; flex-wrap: wrap; }
.campo-busca, .campo-ordem {
  display: flex; align-items: center; gap: 0.5rem; background: #10161d; border: 1px solid #000;
  border-radius: 3px; padding-left: 0.6rem; color: var(--texto-fraco);
}
.campo-busca { flex: 1; min-width: 220px; }
.campo-busca:focus-within, .campo-ordem:focus-within { border-color: var(--destaque); }
.campo-busca input, .campo-ordem select { flex: 1; border: none; box-shadow: none; background: transparent; }
.campo-ordem select option { background: #10161d; }
.linha-filtros .btn { display: flex; align-items: center; gap: 0.35rem; }
.generos { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.chip-genero {
  display: flex; align-items: center; gap: 0.35rem; padding: 0.35rem 0.65rem; font-size: 0.8rem; cursor: pointer;
  background: rgba(0, 0, 0, 0.3); color: var(--texto); border: 1px solid #3d4f63; border-radius: 2px;
}
.chip-genero:hover { border-color: var(--destaque); color: #fff; }
.chip-genero.ativo { background: var(--destaque); border-color: var(--destaque); color: #fff; }

/* Resumo */
.resumo { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0.8rem; margin-bottom: 1.2rem; }
.stat { padding: 0.8rem 1rem; display: flex; flex-direction: column; gap: 0.2rem; }
.stat span { display: flex; align-items: center; gap: 0.4rem; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--texto-fraco); }
.stat strong { font-size: 1.5rem; font-weight: 400; color: #fff; }
.stat small { font-size: 0.7rem; color: #5b6875; }

/* Grade */
.topo-lista { scroll-margin-top: 80px; }
.nada { color: var(--texto-fraco); text-align: center; padding: 2rem; }
.mostrando { color: var(--texto-fraco); font-size: 0.8rem; margin: 0 0 0.8rem; }
.grade { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 1rem; }
.grade.atualizando { opacity: 0.5; transition: opacity 0.2s; }
.jogo { background: rgba(0, 0, 0, 0.25); border-radius: 3px; overflow: hidden; cursor: pointer; transition: transform 0.15s, box-shadow 0.15s; }
.jogo:hover, .jogo.ativo { transform: translateY(-3px); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--destaque); }
.info { padding: 0.7rem 0.8rem; display: flex; flex-direction: column; gap: 0.45rem; }
.info h3 { font-size: 0.98rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tags { display: flex; gap: 0.3rem; flex-wrap: wrap; }
.mais { color: var(--texto-fraco); background: rgba(255, 255, 255, 0.05); }
.numeros { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; font-size: 0.85rem; }
.preco { color: #beee11; white-space: nowrap; }
.plataformas { display: flex; gap: 0.3rem; color: var(--texto-fraco); }
.nota { display: flex; align-items: center; gap: 0.3rem; color: var(--destaque); }

/* Ficha */
.fundo-ficha { position: fixed; inset: 0; z-index: 80; background: rgba(0, 0, 0, 0.55); display: flex; justify-content: flex-end; }
.ficha {
  position: relative; width: min(440px, 100%); height: 100%; overflow-y: auto;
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
.dados dd small { color: var(--texto-fraco); font-size: 0.75rem; }
.lista-plataformas { display: flex; flex-wrap: wrap; gap: 0.6rem; }
.lista-plataformas span { display: inline-flex; align-items: center; gap: 0.3rem; }
.prever { display: flex; justify-content: center; align-items: center; gap: 0.5rem; padding: 0.75rem; }
.parecidos-titulo { margin: 0.5rem 0 0; }
.parecidos { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.4rem; }
.parecidos li { display: flex; align-items: center; gap: 0.6rem; padding: 0.35rem; border-radius: 3px; cursor: pointer; background: rgba(0, 0, 0, 0.2); }
.parecidos li:hover { background: rgba(255, 143, 77, 0.12); }
.mini-capa { width: 92px; flex-shrink: 0; border-radius: 2px; }
.p-info { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.p-info strong { font-weight: 400; color: #fff; font-size: 0.85rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.motivo { display: flex; align-items: center; gap: 0.25rem; flex-wrap: wrap; color: var(--texto-fraco); font-size: 0.72rem; }
.afinidade { color: #ff8f4d; font-family: Consolas, monospace; font-size: 0.85rem; }

.ficha-enter-active, .ficha-leave-active { transition: opacity 0.2s; }
.ficha-enter-active .ficha, .ficha-leave-active .ficha { transition: transform 0.25s ease-out; }
.ficha-enter-from, .ficha-leave-to { opacity: 0; }
.ficha-enter-from .ficha, .ficha-leave-to .ficha { transform: translateX(100%); }

@media (max-width: 600px) { .campo-ordem { flex: 1; } }
</style>
