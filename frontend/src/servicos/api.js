// Cliente único para falar com a API no Render.
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

async function requisicao(caminho, opcoes = {}) {
  const resposta = await fetch(`${API_URL}${caminho}`, {
    headers: { 'Content-Type': 'application/json', ...opcoes.headers },
    ...opcoes,
  })
  if (!resposta.ok) {
    throw new Error(`Erro ${resposta.status} em ${caminho}`)
  }
  return resposta.json()
}

export const api = {
  get: (caminho) => requisicao(caminho),
  post: (caminho, corpo) => requisicao(caminho, { method: 'POST', body: JSON.stringify(corpo) }),
}

export const verificarSaude = () => api.get('/health')
