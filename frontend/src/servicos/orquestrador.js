// Estado do orquestrador compartilhado entre as páginas e o painel "Orquestrador".
//
// Contrato esperado da API (POST /chat/stream, body { pergunta, contexto?, idioma? }):
// a resposta é um stream de linhas JSON (NDJSON ou SSE "data: {...}"), uma por evento:
//   { "tipo": "agente_inicio", "agente": "agente_supervisor", "detalhe": "..." }
//   { "tipo": "plano", "agente": "agente_supervisor", "entendimento": "...", "analise_cruzada": true,
//     "tarefas": [{ "agente": "agente_dados", "nome": "Scout", "funcao": "...", "tarefa": "..." }] }
//   { "tipo": "envelope", "agente": "agente_dados", "envelope": { id, conversa, sequencia, de, para,
//     tipo, modelo, duracao_ms, status, isolado, tokens, conteudo: { texto, caracteres, truncado } } }
//   { "tipo": "metricas", "agente": "agente_dados", "titulo": "...",
//     "itens": [{ "rotulo": "Avaliação média", "valor": "82.3%", "tom": "bom" | "ruim" | "neutro" }] }
//   { "tipo": "roteamento",    "agente": "agente_supervisor", "destino": "agente_dados", "detalhe": "..." }
//   { "tipo": "ferramenta",    "agente": "agente_dados", "ferramenta": "buscar_jogos", "detalhe": "..." }
//   { "tipo": "agente_fim",    "agente": "agente_dados", "detalhe": "..." }
//   { "tipo": "resposta",      "texto": "..." }
//   { "tipo": "erro",          "detalhe": "..." }
// Se a API ou o modelo de IA estiverem fora do ar, o chat mostra o erro. Só há resposta simulada
// quando a pessoa liga o modo demo em Configurações (ver servicos/demo.js).
import { reactive } from 'vue'
import { t, idiomaAtual } from '@/i18n'
import { API_URL } from './api'
import { conexao } from './conexao'
import { roteiroDemo } from './demo'

// Nome, cor, sigla e ícone são fixos; papel e função vêm do idioma atual (getters reativos).
const agente = (id, dados) => ({
  ...dados,
  get papel() { return t(`orquestrador.agentes.${id}.papel`) },
  get funcao() { return t(`orquestrador.agentes.${id}.funcao`) },
})

export const AGENTES = {
  agente_supervisor: agente('agente_supervisor', {
    nome: 'Atlas', sigla: 'ATL', icone: 'rede', cor: '#66c0f4', ferramentas: ['definir_plano', 'consolidar'],
  }),
  agente_dados: agente('agente_dados', {
    nome: 'Scout', sigla: 'SCT', icone: 'banco', cor: '#a4d007', ferramentas: ['buscar_jogos', 'estatisticas'],
  }),
  agente_modelo: agente('agente_modelo', {
    nome: 'Oráculo', sigla: 'ORC', icone: 'chip', cor: '#b77cf2', ferramentas: ['prever_bem_avaliado'],
  }),
  agente_recomendacao: agente('agente_recomendacao', {
    nome: 'Nexus', sigla: 'NXS', icone: 'brilho', cor: '#ff8f4d', ferramentas: ['analisar_recomendacoes', 'buscar_similares', 'metricas_do_mercado'],
  }),
}

// Explicação em linguagem simples de cada ferramenta que os agentes usam (painel do orquestrador).
// Os textos ficam em i18n/*/orquestrador.js; o acesso continua FERRAMENTAS[nome].
const NOMES_FERRAMENTAS = ['definir_plano', 'rotear', 'consolidar', 'buscar_jogos', 'estatisticas', 'analisar_recomendacoes', 'metricas_do_mercado', 'preparar_features', 'prever_bem_avaliado', 'explicar_fatores', 'perfil_do_jogador', 'buscar_similares']
export const FERRAMENTAS = Object.defineProperties({}, Object.fromEntries(NOMES_FERRAMENTAS.map((nome) => [
  nome, { enumerable: true, get: () => t(`orquestrador.ferramentas.${nome}`) },
])))

// O que cada tipo de passo significa, para a legenda do painel.
const NOMES_TIPOS = ['agente_inicio', 'plano', 'metricas', 'roteamento', 'ferramenta', 'agente_fim', 'resposta', 'erro']
export const TIPOS_PASSO = Object.fromEntries(NOMES_TIPOS.map((tipo) => [tipo, {
  get rotulo() { return t(`orquestrador.tipos.${tipo}.rotulo`) },
  get texto() { return t(`orquestrador.tipos.${tipo}.texto`) },
}]))

export const estado = reactive({
  rodando: false,
  modo: null, // 'api' | 'demo'
  pergunta: '',
  agenteAtivo: null,
  visitados: [],
  passos: [],
  plano: null, // { entendimento, analise_cruzada, tarefas: [...] }
  metricas: [], // [{ id, agente, titulo, itens: [{ rotulo, valor, tom }] }]
  envelopes: [], // mensagens JSON trocadas entre os agentes (ver backend orchestrator/envelope.py)
  modelo: null, // modelo de IA usado na última execução
  inicio: 0,
  duracao: 0,
})

let proximoId = 0

function iniciar(pergunta) {
  Object.assign(estado, {
    rodando: true,
    modo: null,
    pergunta,
    agenteAtivo: null,
    visitados: [],
    passos: [],
    plano: null,
    metricas: [],
    envelopes: [],
    inicio: performance.now(),
    duracao: 0,
  })
}

function finalizar() {
  estado.rodando = false
  estado.agenteAtivo = null
  estado.duracao = performance.now() - estado.inicio
  estado.passos.forEach((p) => { if (p.status === 'rodando') p.status = 'ok' })
}

// Títulos dos passos montados no front (no idioma atual; o 'detalhe' vem do backend como está).
const TITULOS = {
  agente_inicio: (e) => t('orquestrador.titulos.assumiu', { nome: AGENTES[e.agente]?.nome ?? e.agente }),
  roteamento: (e) => t('orquestrador.titulos.encaminhou', { nome: AGENTES[e.destino]?.nome ?? e.destino }),
  plano: (e) => (e.tarefas?.length
    ? t('orquestrador.titulos.plano', { nomes: e.tarefas.map((x) => AGENTES[x.agente]?.nome ?? x.agente).join(' + ') })
      + (e.analise_cruzada ? t('orquestrador.titulos.planoNexus') : '')
    : t('orquestrador.titulos.planoDireto')),
  metricas: (e) => e.titulo,
  ferramenta: (e) => t('orquestrador.titulos.ferramenta', { nome: e.ferramenta }),
  agente_fim: (e) => t('orquestrador.titulos.concluiu', { nome: AGENTES[e.agente]?.nome ?? e.agente }),
  resposta: () => t('orquestrador.titulos.resposta'),
  erro: () => t('orquestrador.titulos.erro'),
}

export function registrar(evento) {
  const { tipo, agente } = evento
  // Envelopes têm a própria seção no painel: não entram na linha do tempo.
  if (tipo === 'envelope') {
    if (evento.envelope) {
      estado.envelopes.push(evento.envelope)
      if (evento.envelope.modelo) estado.modelo = evento.envelope.modelo
    }
    return
  }
  if (tipo === 'plano') {
    estado.plano = { entendimento: evento.entendimento || '', analise_cruzada: !!evento.analise_cruzada, tarefas: evento.tarefas || [] }
  }
  if (tipo === 'metricas' && evento.itens?.length) {
    estado.metricas.push({ id: proximoId + 1, agente, titulo: evento.titulo, itens: evento.itens })
  }
  if (agente && tipo !== 'agente_fim') {
    estado.agenteAtivo = agente
    if (!estado.visitados.includes(agente)) estado.visitados.push(agente)
  }
  if (tipo === 'agente_fim') {
    estado.passos.forEach((p) => { if (p.agente === agente && p.status === 'rodando') p.status = 'ok' })
    if (estado.agenteAtivo === agente) estado.agenteAtivo = null
  }
  estado.passos.push({
    id: ++proximoId,
    tipo,
    agente: agente ?? null,
    ferramenta: evento.ferramenta ?? null,
    destino: evento.destino ?? null,
    // getter: o título acompanha a troca de idioma mesmo depois de registrado
    get titulo() { return (TITULOS[tipo] ?? (() => tipo))(evento) },
    detalhe: evento.detalhe ?? (tipo === 'resposta' ? (evento.texto || '').replace(/\*\*|^#+\s|\n-{3,}\n/gm, '').slice(0, 280)
      : tipo === 'plano' ? evento.entendimento
        : tipo === 'metricas' ? (evento.itens || []).slice(0, 3).map((i) => `${i.rotulo}: ${i.valor}`).join(' · ') : ''),
    tempo: performance.now() - estado.inicio,
    status: tipo === 'erro' ? 'erro' : tipo === 'agente_inicio' || tipo === 'ferramenta' ? 'rodando' : 'ok',
  })
}

// ---------- API real ----------
// A pergunta e o contexto da tela vão em campos separados: o backend isola cada um em seu bloco.
async function executarNaApi(pergunta, contexto = '') {
  const resposta = await fetch(`${API_URL}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pergunta: pergunta.slice(0, 2000), contexto: contexto.slice(0, 4000), idioma: idiomaAtual() }),
  })
  if (!resposta.ok || !resposta.body) {
    const corpo = await resposta.json().catch(() => ({}))
    throw new Error(corpo.detail || t('orquestrador.erroApi', { status: resposta.status }))
  }

  estado.modo = 'api'
  const leitor = resposta.body.getReader()
  const decodificador = new TextDecoder()
  let buffer = ''
  let texto = ''

  const processar = (bruta) => {
    const linha = bruta.replace(/^data:\s*/, '').trim()
    if (!linha || linha === '[DONE]') return
    const evento = JSON.parse(linha)
    registrar(evento)
    if (evento.tipo === 'resposta') texto = evento.texto
  }
  for (;;) {
    const { done, value } = await leitor.read()
    if (done) break
    buffer += decodificador.decode(value, { stream: true })
    const linhas = buffer.split('\n')
    buffer = linhas.pop()
    linhas.forEach(processar)
  }
  processar(buffer + decodificador.decode()) // última linha, se o stream não terminou com \n
  return texto
}

// ---------- Simulação (modo DEMO) ----------
const esperar = (ms) => new Promise((r) => setTimeout(r, ms))

export async function executarRoteiro(eventos) {
  let texto = ''
  for (const [atraso, evento] of eventos) {
    await esperar(atraso)
    registrar(evento)
    if (evento.tipo === 'resposta') texto = evento.texto
  }
  return texto
}

// opcoes.contexto: texto enviado junto com a pergunta (ex.: o resultado de uma previsão),
// para o chat de insights poder perguntar sobre ele.
export async function executarPergunta(pergunta, opcoes = {}) {
  const { contexto = '' } = opcoes
  iniciar(pergunta)
  try {
    if (conexao.demo) {
      estado.modo = 'demo'
      return await executarRoteiro(roteiroDemo(pergunta, contexto))
    }
    return await executarNaApi(pergunta, contexto)
  } catch (erro) {
    if (erro instanceof TypeError) erro = new Error(t('orquestrador.erroConexao'))
    registrar({ tipo: 'erro', detalhe: erro.message })
    throw erro
  } finally {
    finalizar()
  }
}

// Usado pelas outras páginas para mostrar no painel uma execução local/simulada.
export async function executarTarefaDemo(titulo, eventos) {
  iniciar(titulo)
  estado.modo = 'demo'
  try {
    return await executarRoteiro(eventos)
  } finally {
    finalizar()
  }
}

// Mostra no painel os passos que a API devolveu (ex.: POST /previsao), no ritmo em que aconteceram
// (com um mínimo por passo para dar tempo de ver).
export async function reproduzirPassosDaApi(titulo, passos) {
  iniciar(titulo)
  estado.modo = 'api'
  try {
    await executarRoteiro(passos.map(({ ms = 0, ...evento }) => [Math.max(ms, 180), evento]))
  } finally {
    finalizar()
  }
}
