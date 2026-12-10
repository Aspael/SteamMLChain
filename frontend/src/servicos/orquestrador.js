// Estado do orquestrador compartilhado entre as páginas e o painel "Orquestrador".
//
// Contrato esperado da API (POST /chat/stream, body { pergunta, contexto? }):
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
// Se a API ou o modelo de IA estiverem fora do ar, o chat mostra o erro (não há resposta simulada).
import { reactive } from 'vue'
import { API_URL } from './api'

export const AGENTES = {
  agente_supervisor: {
    nome: 'Atlas',
    papel: 'Supervisor',
    sigla: 'ATL',
    icone: 'rede',
    cor: '#66c0f4',
    funcao: 'Entende a pergunta, monta o plano, distribui as tarefas e junta tudo na resposta final.',
    ferramentas: ['definir_plano', 'consolidar'],
  },
  agente_dados: {
    nome: 'Scout',
    papel: 'Analista de dados',
    sigla: 'SCT',
    icone: 'banco',
    cor: '#a4d007',
    funcao: 'Vasculha o dataset da Steam: busca jogos, filtra e calcula as métricas (avaliação, preço, % bem avaliados).',
    ferramentas: ['buscar_jogos', 'estatisticas'],
  },
  agente_modelo: {
    nome: 'Oráculo',
    papel: 'Modelo de ML',
    sigla: 'ORC',
    icone: 'chip',
    cor: '#b77cf2',
    funcao: 'Usa o modelo campeão (Random Forest) para estimar a chance de um jogo ser bem avaliado.',
    ferramentas: ['prever_bem_avaliado'],
  },
  agente_recomendacao: {
    nome: 'Nexus',
    papel: 'Recomendação e métricas',
    sigla: 'NXS',
    icone: 'brilho',
    cor: '#ff8f4d',
    funcao: 'Indica jogos parecidos, analisa as métricas das recomendações e apoia o Scout interpretando os números.',
    ferramentas: ['analisar_recomendacoes', 'buscar_similares', 'metricas_do_mercado'],
  },
}

// Explicação em linguagem simples de cada ferramenta que os agentes usam (painel do orquestrador).
export const FERRAMENTAS = {
  definir_plano: 'Entende o pedido e divide o trabalho: quem da equipe faz o quê.',
  rotear: 'Lê o pedido e decide qual especialista deve cuidar dele.',
  consolidar: 'Junta métricas, análises e resultados em uma resposta única.',
  buscar_jogos: 'Procura jogos no dataset da Steam e calcula as métricas do grupo encontrado.',
  estatisticas: 'Calcula avaliação média/mediana, % bem avaliados, preços e compara com o dataset.',
  analisar_recomendacoes: 'Recomenda jogos parecidos e compara as métricas deles com o jogo de referência.',
  metricas_do_mercado: 'Busca as métricas do gênero no dataset para comparar com o mercado.',
  preparar_features: 'Transforma o formulário (gêneros, preço, plataformas...) nos números que o modelo entende.',
  prever_bem_avaliado: 'Roda o Random Forest e devolve a probabilidade de o jogo ter 80%+ de avaliações positivas.',
  explicar_fatores: 'Mede quanto cada característica empurrou a probabilidade para cima ou para baixo.',
  perfil_do_jogador: 'Descobre do que você gosta a partir do jogo citado.',
  buscar_similares: 'Encontra jogos com gêneros, preço e avaliação parecidos.',
}

// O que cada tipo de passo significa, para a legenda do painel.
export const TIPOS_PASSO = {
  agente_inicio: { rotulo: 'Assumiu', texto: 'um agente começou a trabalhar no pedido' },
  plano: { rotulo: 'Plano', texto: 'o Atlas dividiu o trabalho entre os especialistas' },
  metricas: { rotulo: 'Métricas', texto: 'números calculados direto do dataset ou do modelo' },
  roteamento: { rotulo: 'Encaminhou', texto: 'o supervisor passou a tarefa para um especialista' },
  ferramenta: { rotulo: 'Ferramenta', texto: 'o agente executou uma função (busca, cálculo, modelo)' },
  agente_fim: { rotulo: 'Concluiu', texto: 'o agente terminou e devolveu o resultado' },
  resposta: { rotulo: 'Resposta', texto: 'a resposta final foi entregue' },
  erro: { rotulo: 'Erro', texto: 'algo falhou nessa etapa' },
}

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

const TITULOS = {
  agente_inicio: (e) => `${AGENTES[e.agente]?.nome ?? e.agente} assumiu`,
  roteamento: (e) => `Encaminhou para ${AGENTES[e.destino]?.nome ?? e.destino}`,
  plano: (e) => (e.tarefas?.length
    ? `Plano: ${e.tarefas.map((t) => AGENTES[t.agente]?.nome ?? t.agente).join(' + ')}${e.analise_cruzada ? ' + análise do Nexus' : ''}`
    : 'Plano: responder direto'),
  metricas: (e) => e.titulo,
  ferramenta: (e) => `Ferramenta: ${e.ferramenta}`,
  agente_fim: (e) => `${AGENTES[e.agente]?.nome ?? e.agente} concluiu`,
  resposta: () => 'Resposta final entregue',
  erro: () => 'Erro na execução',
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
    titulo: (TITULOS[tipo] ?? (() => tipo))(evento),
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
    body: JSON.stringify({ pergunta: pergunta.slice(0, 2000), contexto: contexto.slice(0, 4000) }),
  })
  if (!resposta.ok || !resposta.body) {
    const corpo = await resposta.json().catch(() => ({}))
    throw new Error(corpo.detail || `Erro ${resposta.status} na API`)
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
    return await executarNaApi(pergunta, contexto)
  } catch (erro) {
    if (erro instanceof TypeError) erro = new Error('não foi possível conectar à API')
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
