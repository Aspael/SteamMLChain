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
import { JOGOS_DEMO } from './dadosDemo'
import { eventosRecomendacao, jogoCitado, recomendarParecidos } from './recomendacao'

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
async function executarNaApi(pergunta) {
  if (pergunta.length > 2000) pergunta = pergunta.slice(0, 2000)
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
  const querRecomendacao = /recomend|parecid|similar|gostei|curti|indica|sugere|sugest|o que (mais )?jogar/.test(p)
  const querModelo = /prev|simul|estim|chance|bem avaliad|tende|sucesso|modelo/.test(p)
  const querDados = (!querModelo && !querRecomendacao) || /compar|m[ée]dia|top|lista|quais/.test(p)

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
      [600, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_modelo', detalhe: 'Pedido de previsão' }],
      [300, { tipo: 'agente_inicio', agente: 'agente_modelo', detalhe: 'Carregando o modelo campeão' }],
      [700, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'preparar_features', detalhe: 'gêneros, plataformas e preço normalizados' }],
      [900, { tipo: 'ferramenta', agente: 'agente_modelo', ferramenta: 'prever_bem_avaliado', detalhe: 'inferência concluída' }],
      [400, { tipo: 'agente_fim', agente: 'agente_modelo', detalhe: 'Previsão enviada ao supervisor' }],
    )
  }
  let texto = `[DEMO] Resposta simulada para: "${pergunta}". A API está offline (ou sem chave do LLM); com ela no ar, a resposta real dos agentes aparece aqui.`
  if (querRecomendacao) {
    const base = jogoCitado(pergunta)
    const recs = base
      ? recomendarParecidos(base)
      : [...JOGOS_DEMO].sort((a, b) => b.avaliacao - a.avaliacao).slice(0, 4).map((jogo) => ({ jogo, score: jogo.avaliacao / 100 }))
    ev.push(...eventosRecomendacao(base, recs))
    const lista = recs.map((r, i) => `${i + 1}. ${r.jogo.nome} (${Math.round(r.score * 100)}% de afinidade)`).join('\n')
    texto = base
      ? `[DEMO] Se você curtiu ${base.nome}, o Nexus recomenda:\n${lista}`
      : `[DEMO] Não achei um jogo de referência na pergunta, então aqui vão os mais bem avaliados:\n${lista}\n\nDica: cite um jogo (ex.: "gostei de Hades") para recomendações parecidas.`
  }
  ev.push(
    [600, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Consolidando a resposta' }],
    [300, { tipo: 'resposta', texto }],
  )
  return ev
}

// opcoes.contexto: texto enviado junto com a pergunta (ex.: o resultado de uma previsão),
// para o chat de insights poder perguntar sobre ele.
// opcoes.respostaDemo(pergunta): resposta local usada quando a API estiver fora do ar.
export async function executarPergunta(pergunta, opcoes = {}) {
  const { contexto = '', respostaDemo = null } = opcoes
  iniciar(pergunta)
  try {
    try {
      const completa = contexto
        ? `${pergunta}\n\n[Contexto da tela, use para responder]\n${contexto}`
        : pergunta
      return await executarNaApi(completa)
    } catch (erro) {
      // Só cai para a simulação se nada chegou da API.
      if (estado.modo === 'api') throw erro
      estado.modo = 'demo'
      if (respostaDemo) {
        return await executarRoteiro([
          [250, { tipo: 'agente_inicio', agente: 'agente_supervisor', detalhe: 'Lendo a pergunta e o resultado na tela' }],
          [500, { tipo: 'ferramenta', agente: 'agente_supervisor', ferramenta: 'consolidar', detalhe: 'Respondendo com base no resultado (simulação local)' }],
          [400, { tipo: 'agente_fim', agente: 'agente_supervisor', detalhe: 'Resposta pronta' }],
          [200, { tipo: 'resposta', texto: `[DEMO] ${respostaDemo(pergunta)}` }],
        ])
      }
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
