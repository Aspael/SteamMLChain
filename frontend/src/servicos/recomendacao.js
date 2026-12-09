// Recomendação feita no próprio front (modo DEMO) pelo agente Nexus.
// Similaridade = gêneros em comum (60%) + preço parecido (20%) + avaliação parecida (20%).
import { JOGOS_DEMO } from './dadosDemo'

export function similaridade(a, b) {
  const ga = new Set(a.generos)
  const comuns = b.generos.filter((g) => ga.has(g)).length
  const generos = comuns / new Set([...a.generos, ...b.generos]).size
  const preco = 1 - Math.min(Math.abs(a.preco - b.preco) / 60, 1)
  const avaliacao = 1 - Math.min(Math.abs(a.avaliacao - b.avaliacao) / 40, 1)
  return generos * 0.6 + preco * 0.2 + avaliacao * 0.2
}

export function recomendarParecidos(base, quantidade = 4) {
  return JOGOS_DEMO.filter((j) => j.id !== base.id)
    .map((j) => ({
      jogo: j,
      score: similaridade(base, j),
      motivo: j.generos.filter((g) => base.generos.includes(g)),
    }))
    .sort((a, b) => b.score - a.score)
    .slice(0, quantidade)
}

