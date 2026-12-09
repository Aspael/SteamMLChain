// Análise de preço: compara o preço do jogo com os lançamentos mais recentes do mesmo gênero no dataset.
import { jogosApi } from './api'
import { JOGOS_DEMO } from './dadosDemo'
import { formatarPreco } from './moeda'

function quantil(lista, q) {
  const s = [...lista].sort((a, b) => a - b)
  const i = (s.length - 1) * q
  const lo = Math.floor(i)
  const hi = Math.ceil(i)
  return s[lo] + (s[hi] - s[lo]) * (i - lo)
}

const fracaoBem = (lista) => (lista.length ? lista.filter((j) => j.avaliacao >= 80).length / lista.length : null)
const pct = (v) => `${Math.round(v * 100)}%`

export async function analisarPreco(corpo) {
  const genero = corpo.generos[0] ?? ''
  let jogos
  let fonte
  try {
    const r = await jogosApi.listar({ busca: '', genero, ordem: 'recentes', limite: 100, offset: 0 })
    jogos = r.jogos
    fonte = 'api'
  } catch {
    jogos = JOGOS_DEMO.filter((j) => !genero || j.generos.includes(genero))
    fonte = 'demo'
  }

  const pagos = jogos.filter((j) => j.preco > 0)
  if (pagos.length < 3) return null
  const precos = pagos.map((j) => j.preco)
  const p25 = quantil(precos, 0.25)
  const mediana = quantil(precos, 0.5)
  const p75 = quantil(precos, 0.75)
  const anos = jogos.map((j) => j.ano)
  const preco = corpo.preco

  // Jogos com preço parecido com o seu (±25%, no mínimo ±US$ 3): como foram avaliados?
  const vizinhos = pagos.filter((j) => Math.abs(j.preco - preco) <= Math.max(3, preco * 0.25))

  let veredito
  if (preco === 0) veredito = { tipo: 'gratis', titulo: 'Jogo gratuito', cor: 'var(--destaque)' }
  else if (preco < p25) veredito = { tipo: 'abaixo', titulo: 'Abaixo do mercado', cor: 'var(--laranja)' }
  else if (preco > p75) veredito = { tipo: 'acima', titulo: 'Acima do mercado', cor: 'var(--vermelho)' }
  else veredito = { tipo: 'dentro', titulo: 'Dentro do mercado', cor: 'var(--verde)' }

  const maisBaratos = precos.filter((p) => p < preco).length / precos.length // fração que custa menos que você
  const maisCaros = precos.filter((p) => p > preco).length / precos.length // fração que custa mais que você
  const explicacao = {
    gratis: `Entre os lançamentos recentes de ${genero || 'todos os gêneros'}, ${pct(jogos.filter((j) => j.preco === 0).length / jogos.length)} são gratuitos. Se você cobrar, a faixa mais comum vai de ${formatarPreco(p25)} a ${formatarPreco(p75)}.`,
    abaixo: `Seu preço é mais barato que ${pct(maisCaros)} dos lançamentos recentes. Pode atrair compradores, mas talvez você esteja deixando dinheiro na mesa: a faixa mais comum vai de ${formatarPreco(p25)} a ${formatarPreco(p75)}.`,
    dentro: `Seu preço está na faixa em que fica a metade central dos lançamentos recentes (${formatarPreco(p25)} a ${formatarPreco(p75)}). É um valor que o público desse gênero já está acostumado a pagar.`,
    acima: `Seu preço é mais caro que ${pct(maisBaratos)} dos lançamentos recentes. Isso pode funcionar se o jogo for grande ou muito polido, mas os jogadores tendem a cobrar mais qualidade, o que costuma pesar nas avaliações.`,
  }[veredito.tipo]

  return {
    genero,
    fonte,
    total: jogos.length,
    amostra: pagos.length,
    anoMin: Math.min(...anos),
    anoMax: Math.max(...anos),
    p25,
    mediana,
    p75,
    maximo: quantil(precos, 0.95),
    preco,
    veredito,
    explicacao,
    vizinhos: vizinhos.length,
    bemVizinhos: fracaoBem(vizinhos),
    bemGeral: fracaoBem(pagos),
  }
}

export function contextoPreco(a) {
  if (!a) return ''
  return `Preço vs. ${a.amostra} lançamentos recentes pagos de ${a.genero || 'todos os gêneros'} (${a.anoMin}-${a.anoMax}): 25% = US$ ${a.p25.toFixed(2)}, mediana = US$ ${a.mediana.toFixed(2)}, 75% = US$ ${a.p75.toFixed(2)}. Veredito: ${a.veredito.titulo}.`
    + (a.bemVizinhos !== null ? ` Jogos com preço parecido: ${pct(a.bemVizinhos)} bem avaliados (geral: ${pct(a.bemGeral)}).` : '')
}
