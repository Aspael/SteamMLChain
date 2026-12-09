// Estado do orquestrador compartilhado entre as páginas e o painel "Orquestrador".
//
// Contrato esperado da API (POST /chat/stream, body { pergunta }):
// a resposta é um stream de linhas JSON (NDJSON ou SSE "data: {...}"), uma por evento:
//   { "tipo": "agente_inicio", "agente": "agente_supervisor", "detalhe": "..." }
//   { "tipo": "roteamento",    "agente": "agente_supervisor", "destino": "agente_dados", "detalhe": "..." }
//   { "tipo": "ferramenta",    "agente": "agente_dados", "ferramenta": "buscar_jogos", "detalhe": "..." }
//   { "tipo": "agente_fim",    "agente": "agente_dados", "detalhe": "..." }
//   { "tipo": "resposta",      "texto": "..." }
//   { "tipo": "erro",          "detalhe": "..." }
// Se a rota não existir ou a API estiver fora do ar, o front roda uma simulação (modo DEMO).
import { reactive } from 'vue'
import { API_URL } from './api'

export const AGENTES = {
  agente_supervisor: { nome: 'Supervisor', sigla: 'SUP', cor: '#66c0f4' },
  agente_dados: { nome: 'Dados', sigla: 'DAD', cor: '#a4d007' },
  agente_modelo: { nome: 'Modelo ML', sigla: 'MOD', cor: '#b77cf2' },
}

export const estado = reactive({
  rodando: false,
  modo: null, // 'api' | 'demo'
  pergunta: '',
  agenteAtivo: null,
  visitados: [],
  passos: [],
  inicio: 0,
  duracao: 0,
  aberto: true,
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
    inicio: performance.now(),
    duracao: 0,
    aberto: true,
  })
}

function finalizar() {
  estado.rodando = false
  estado.agenteAtivo = null
  estado.duracao = performance.now() - estado.inicio
  estado.passos.forEach((p) => { if (p.status === 'rodando') p.status = 'ok' })
}

const TITULOS = {
  agente_inicio: (e) => `${AGENTES[e.agente]?.nome ?? e.agente} assumiu`,
  roteamento: (e) => `Encaminhou para ${AGENTES[e.destino]?.nome ?? e.destino}`,
  ferramenta: (e) => `Ferramenta: ${e.ferramenta}`,
  agente_fim: (e) => `${AGENTES[e.agente]?.nome ?? e.agente} concluiu`,
  resposta: () => 'Resposta final entregue',
  erro: () => 'Erro na execução',
}

export function registrar(evento) {
  const { tipo, agente } = evento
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
    titulo: (TITULOS[tipo] ?? (() => tipo))(evento),
    detalhe: evento.detalhe ?? (tipo === 'resposta' ? evento.texto : ''),
    tempo: performance.now() - estado.inicio,
    status: tipo === 'erro' ? 'erro' : tipo === 'agente_inicio' || tipo === 'ferramenta' ? 'rodando' : 'ok',
  })
}

// ---------- API real ----------
async function executarNaApi(pergunta) {
  const resposta = await fetch(`${API_URL}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pergunta }),
  })
  if (!resposta.ok || !resposta.body) throw new Error(`HTTP ${resposta.status}`)

  estado.modo = 'api'
  const leitor = resposta.body.getReader()
  const decodificador = new TextDecoder()
  let buffer = ''
  let texto = ''

  for (;;) {
    const { done, value } = await leitor.read()
    if (done) break
    buffer += decodificador.decode(value, { stream: true })
    const linhas = buffer.split('\n')
    buffer = linhas.pop()
    for (const bruta of linhas) {
      const linha = bruta.replace(/^data:\s*/, '').trim()
      if (!linha || linha === '[DONE]') continue
      const evento = JSON.parse(linha)
      registrar(evento)
      if (evento.tipo === 'resposta') texto = evento.texto
    }
  }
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

function roteiroChat(pergunta) {
  const p = pergunta.toLowerCase()
  const querModelo = /prev|simul|estim|quanto|custar|pre[çc]o ideal|modelo/.test(p)
  const querDados = !querModelo || /compar|m[ée]dia|top|lista|quais/.test(p)

  const ev = [
    [250, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Analisando a intenção da pergunta' }],
  ]
  if (querDados) {
    ev.push(
      [700, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_dados', detalhe: 'Pergunta sobre o dataset' }],
      [300, { tipo: 'agente_inicio', agente: 'agente_dados', detalhe: 'Consultando o dataset da release v1.0.0' }],
      [800, { tipo: 'ferramenta', agente: 'agente_dados', ferramenta: 'buscar_jogos', detalhe: 'filtro aplicado · 128 jogos encontrados' }],
      [700, { tipo: 'ferramenta', agente: 'agente_dados', ferramenta: 'estatisticas', detalhe: 'média, mediana e distribuição calculadas' }],
      [400, { tipo: 'agente_fim', agente: 'agente_dados', detalhe: 'Resumo enviado ao supervisor' }],
    )
  }
  if (querModelo) {
    ev.push(
      [600, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_modelo', detalhe: 'Pedido de previsão/simulação' }],
      [300, { tipo: 'agente_inicio', agente: 'agente_modelo', detalhe: 'Carregando o modelo campeão' }],
      [700, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'preparar_features', detalhe: 'gêneros, plataformas e preço normalizados' }],
      [900, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever', detalhe: 'inferência concluída' }],
      [400, { tipo: 'agente_fim', agente: 'agente_modelo', detalhe: 'Previsão enviada ao supervisor' }],
    )
  }
  ev.push(
    [600, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Consolidando a resposta' }],
    [300, {
      tipo: 'resposta',
      texto: `[DEMO] Resposta simulada para: "${pergunta}". Quando a API tiver a rota /chat/stream, a resposta real dos agentes aparece aqui.`,
    }],
  )
  return ev
}

export async function executarPergunta(pergunta) {
  iniciar(pergunta)
  try {
    try {
      return await executarNaApi(pergunta)
    } catch (erro) {
      // Só cai para a simulação se nada chegou da API.
      if (estado.modo === 'api') throw erro
      estado.modo = 'demo'
      return await executarRoteiro(roteiroChat(pergunta))
    }
  } catch (erro) {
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
