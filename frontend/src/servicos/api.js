import { t } from '@/i18n'
// Cliente único para falar com a API no Render.
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

// Sem resposta em `tempoLimite` ms, a chamada falha e a tela usa o modo DEMO.
// 60 s porque o plano gratuito do Render "dorme" e a primeira resposta pode levar ~50 s.
async function requisicao(caminho, opcoes = {}, tempoLimite = 60000) {
  const controle = new AbortController()
  const timer = setTimeout(() => controle.abort(), tempoLimite)
  try {
    const resposta = await fetch(`${API_URL}${caminho}`, {
      headers: { 'Content-Type': 'application/json', ...opcoes.headers },
      signal: controle.signal,
      ...opcoes,
    })
    if (!resposta.ok) {
      const corpo = await resposta.json().catch(() => ({}))
      throw new Error(corpo.detail || t('orquestrador.erroCaminho', { status: resposta.status, caminho }))
    }
    return resposta.json()
  } finally {
    clearTimeout(timer)
  }
}

export const api = {
  get: (caminho) => requisicao(caminho),
  post: (caminho, corpo) => requisicao(caminho, { method: 'POST', body: JSON.stringify(corpo) }),
}

export const verificarSaude = () => api.get('/health')

// Rotas do backend (ver src/steam_agent/api/main.py)
export const jogosApi = {
  listar: (filtros) => api.get(`/jogos?${new URLSearchParams(filtros)}`),
  generos: () => api.get('/jogos/generos'),
  parecidos: (appId, limite = 4) => api.get(`/jogos/${appId}/parecidos?limite=${limite}`),
}

export const preverAvaliacao = (entrada) => api.post('/previsao', entrada)

export const sobreDados = () => api.get('/sobre')

// Testa se o modelo de IA dos agentes responde (o backend guarda o resultado por 10 min).
export const statusLlm = (forcar = false) => api.get(`/status/llm${forcar ? '?forcar=true' : ''}`)
