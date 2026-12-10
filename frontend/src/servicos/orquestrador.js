// Estado do orquestrador compartilhado entre as páginas e o painel "Orquestrador".
//
// Contrato esperado da API (POST /chat/stream, body { pergunta, contexto? }):
// a resposta é um stream de linhas JSON (NDJSON ou SSE "data: {...}"), uma por evento:
//   { "tipo": "agente_inicio", "agente": "agente_supervisor", "detalhe": "..." }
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
    funcao: 'Recebe sua pergunta, decide qual agente aciona e junta tudo na resposta final.',
    ferramentas: ['rotear', 'consolidar'],
  },
  agente_dados: {
    nome: 'Scout',
    papel: 'Analista de dados',
    sigla: 'SCT',
    icone: 'banco',
    cor: '#a4d007',
    funcao: 'Vasculha o dataset da Steam: busca jogos, filtra e calcula estatísticas.',
    ferramentas: ['buscar_jogos', 'estatisticas'],
  },
  agente_modelo: {
    nome: 'Oráculo',
    papel: 'Modelo de ML',
    sigla: 'ORC',
    icone: 'chip',
    cor: '#b77cf2',
    funcao: 'Usa o modelo campeão (Random Forest) para estimar a chance de um jogo ser bem avaliado.',
    ferramentas: ['preparar_features', 'prever_bem_avaliado'],
  },
  agente_recomendacao: {
    nome: 'Nexus',
    papel: 'Recomendação',
    sigla: 'NXS',
    icone: 'brilho',
    cor: '#ff8f4d',
    funcao: 'Descobre do que você gosta e indica jogos parecidos por gênero, preço e avaliação.',
    ferramentas: ['perfil_do_jogador', 'buscar_similares'],
  },
}

// Explicação em linguagem simples de cada ferramenta que os agentes usam (painel do orquestrador).
export const FERRAMENTAS = {
  rotear: 'Lê o pedido e decide qual especialista deve cuidar dele.',
  consolidar: 'Junta o que os especialistas devolveram em uma resposta única.',
  buscar_jogos: 'Procura jogos no dataset da Steam com os filtros pedidos.',
  estatisticas: 'Calcula médias, medianas e contagens sobre um grupo de jogos.',
  preparar_features: 'Transforma o formulário (gêneros, preço, plataformas...) nos números que o modelo entende.',
  prever_bem_avaliado: 'Roda o Random Forest e devolve a probabilidade de o jogo ter 80%+ de avaliações positivas.',
  explicar_fatores: 'Mede quanto cada característica empurrou a probabilidade para cima ou para baixo.',
  perfil_do_jogador: 'Descobre do que você gosta a partir do jogo citado.',
  buscar_similares: 'Encontra jogos com gêneros, preço e avaliação parecidos.',
}

// O que cada tipo de passo significa, para a legenda do painel.
export const TIPOS_PASSO = {
  agente_inicio: { rotulo: 'Assumiu', texto: 'um agente começou a trabalhar no pedido' },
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
    ferramenta: evento.ferramenta ?? null,
    destino: evento.destino ?? null,
    titulo: (TITULOS[tipo] ?? (() => tipo))(evento),
    detalhe: evento.detalhe ?? (tipo === 'resposta' ? evento.texto : ''),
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
