// Estado das conexões do site: a API (globo) e o modelo de IA dos agentes (chip).
// Compartilhado entre a engrenagem do topo (alerta) e a lista dentro de Configurações.
import { reactive } from 'vue'
import { statusLlm, verificarSaude } from '@/servicos/api'

export const conexao = reactive({
  api: { status: 'verificando', ms: null },
  ia: { status: 'verificando', ms: null, modelo: '', detalhe: '' },
})

export async function testarApi() {
  const api = conexao.api
  api.status = 'verificando'
  const inicio = performance.now()
  try {
    await verificarSaude()
    api.status = 'online'
  } catch {
    api.status = 'offline'
  }
  api.ms = Math.round(performance.now() - inicio)
}

export async function testarIa(forcar = false) {
  const ia = conexao.ia
  ia.status = 'verificando'
  try {
    const r = await statusLlm(forcar)
    ia.modelo = (r.modelo || '').replace(/^[a-z]+:/, '')
    ia.ms = r.ms ?? null
    ia.detalhe = r.detalhe || ''
    ia.status = r.conectado ? 'online' : 'offline'
  } catch (erro) {
    ia.detalhe = erro.message
    ia.status = 'offline'
  }
}

// Primeiro teste ao abrir o site: a IA só é testada se a API respondeu.
let iniciado = false
export async function iniciarConexao() {
  if (iniciado) return
  iniciado = true
  await testarApi()
  if (conexao.api.status === 'online') testarIa()
  else conexao.ia.status = 'offline'
}
