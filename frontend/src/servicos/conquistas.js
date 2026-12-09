// Jornada do desenvolvedor: missões ligadas às ferramentas, com XP e conquistas.
// O progresso fica no navegador (localStorage). Cada missão é concluída por uma ação real
// (abrir um jogo, fazer uma previsão, comparar, perguntar aos agentes).
import { computed, reactive } from 'vue'

export const MISSOES = [
  {
    id: 'explorar',
    fase: 1,
    titulo: 'Conheça o mercado',
    descricao: 'Veja jogos parecidos com o seu que já estão na Steam: quanto cobram e como foram avaliados.',
    acao: 'Abra a ficha de um jogo',
    rota: '/jogos',
    xp: 100,
    conquista: 'Pesquisador de mercado',
    cor: '#ff8f4d',
  },
  {
    id: 'prever',
    fase: 2,
    titulo: 'Acerte o preço',
    descricao: 'Descreva seu jogo e compare seu preço com os lançamentos recentes do gênero, junto com a chance de ser bem avaliado.',
    acao: 'Faça uma previsão',
    rota: '/ferramentas/previsao',
    xp: 250,
    conquista: 'Preço na mira',
    cor: '#b77cf2',
  },
  {
    id: 'comparar',
    fase: 3,
    titulo: 'Estude a concorrência',
    descricao: 'Coloque dois jogos lado a lado e descubra o que faz um ir melhor que o outro.',
    acao: 'Compare dois jogos',
    rota: '/ferramentas/comparar',
    xp: 200,
    conquista: 'Olho no rival',
    cor: '#66c0f4',
  },
  {
    id: 'perguntar',
    fase: 4,
    titulo: 'Consulte os especialistas',
    descricao: 'Tire dúvidas sobre o seu lançamento com os agentes de IA, em português, do seu jeito.',
    acao: 'Faça uma pergunta',
    rota: '/ferramentas/agentes',
    xp: 150,
    conquista: 'Conselho dos agentes',
    cor: '#a4d007',
  },
]

const NIVEIS = [
  { xp: 0, titulo: 'Ideia no papel' },
  { xp: 100, titulo: 'Dev em pesquisa' },
  { xp: 350, titulo: 'Dev estrategista' },
  { xp: 550, titulo: 'Quase lá' },
  { xp: 700, titulo: 'Pronto para lançar' },
]

const CHAVE = 'jornada-dev'
const lido = (() => {
  try { return JSON.parse(localStorage.getItem(CHAVE)) ?? [] } catch { return [] }
})()

export const progresso = reactive({ feitas: lido, toast: null })

export const xpTotal = computed(() => MISSOES.filter((m) => progresso.feitas.includes(m.id)).reduce((s, m) => s + m.xp, 0))
export const xpMaximo = MISSOES.reduce((s, m) => s + m.xp, 0)
export const nivel = computed(() => {
  // (sem findLastIndex: não existe em navegadores mais antigos)
  const i = NIVEIS.reduce((achado, n, idx) => (xpTotal.value >= n.xp ? idx : achado), 0)
  return { numero: i + 1, titulo: NIVEIS[i].titulo }
})
export const proximaMissao = computed(() => MISSOES.find((m) => !progresso.feitas.includes(m.id)) ?? null)

let timerToast
export function concluir(id) {
  if (progresso.feitas.includes(id)) return
  const missao = MISSOES.find((m) => m.id === id)
  if (!missao) return
  progresso.feitas.push(id)
  localStorage.setItem(CHAVE, JSON.stringify(progresso.feitas))
  clearTimeout(timerToast)
  progresso.toast = { ...missao, chave: Date.now() }
  timerToast = setTimeout(() => { progresso.toast = null }, 5500)
}

export function reiniciarJornada() {
  progresso.feitas.splice(0)
  localStorage.removeItem(CHAVE)
}
