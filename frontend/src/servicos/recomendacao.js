// Recomendação feita no próprio front (modo DEMO) pelo agente Nexus.
// Similaridade = gêneros em comum (60%) + preço parecido (20%) + avaliação parecida (20%).
import { JOGOS_DEMO } from './dadosDemo'

const precoFinal = (j) => j.preco * (1 - j.desconto / 100)

export function similaridade(a, b) {
  const ga = new Set(a.generos)
  const comuns = b.generos.filter((g) => ga.has(g)).length
  const generos = comuns / new Set([...a.generos, ...b.generos]).size
  const preco = 1 - Math.min(Math.abs(precoFinal(a) - precoFinal(b)) / 60, 1)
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

// Acha um jogo citado no texto (ex.: "gostei de Hades").
export function jogoCitado(texto) {
  const t = texto.toLowerCase()
  return [...JOGOS_DEMO]
    .sort((a, b) => b.nome.length - a.nome.length)
    .find((j) => t.includes(j.nome.toLowerCase().split(':')[0]))
}

export function eventosRecomendacao(base, recomendados) {
  return [
    [600, { tipo: 'roteamento', agente: 'agente_supervisor', destino: 'agente_recomendacao', detalhe: 'Pedido de recomendação' }],
    [300, { tipo: 'agente_inicio', agente: 'agente_recomendacao', detalhe: base ? `Jogo de referência: ${base.nome}` : 'Sem jogo de referência, usando os mais bem avaliados' }],
    [700, { tipo: 'ferramenta', agente: 'agente_recomendacao', ferramenta: 'perfil_do_jogador', detalhe: base ? `gêneros: ${base.generos.join(', ')}` : 'perfil genérico' }],
    [800, { tipo: 'ferramenta', agente: 'agente_recomendacao', ferramenta: 'buscar_similares', detalhe: `${recomendados.length} jogos ranqueados por similaridade` }],
    [400, { tipo: 'agente_fim', agente: 'agente_recomendacao', detalhe: 'Recomendações enviadas ao supervisor' }],
  ]
}
