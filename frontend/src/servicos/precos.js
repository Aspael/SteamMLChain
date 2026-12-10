// Análise de preço: compara o preço do jogo com os lançamentos mais recentes do mesmo gênero no dataset.
import { nomeGenero, t } from '@/i18n'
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

  let tipo
  if (preco === 0) tipo = 'gratis'
  else if (preco < p25) tipo = 'abaixo'
  else if (preco > p75) tipo = 'acima'
  else tipo = 'dentro'
  const COR = { gratis: 'var(--destaque)', abaixo: 'var(--laranja)', acima: 'var(--vermelho)', dentro: 'var(--verde)' }
  // Getter: o título acompanha a troca de idioma mesmo com a análise guardada num ref.
  const veredito = { tipo, cor: COR[tipo], get titulo() { return t(`precos.veredito.${tipo}`) } }

  const maisBaratos = precos.filter((p) => p < preco).length / precos.length // fração que custa menos que você
  const maisCaros = precos.filter((p) => p > preco).length / precos.length // fração que custa mais que você
  const gratuitos = jogos.filter((j) => j.preco === 0).length / jogos.length
  const dadosExplicacao = () => ({
    genero: genero ? nomeGenero(genero) : t('precos.todosGeneros'),
    gratuitos: pct(gratuitos),
    pct: pct(tipo === 'abaixo' ? maisCaros : maisBaratos),
    p25: formatarPreco(p25),
    p75: formatarPreco(p75),
  })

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
    get explicacao() { return t(`precos.explicacao.${tipo}`, dadosExplicacao()) },
    vizinhos: vizinhos.length,
    bemVizinhos: fracaoBem(vizinhos),
    bemGeral: fracaoBem(pagos),
  }
}

export function contextoPreco(a) {
  if (!a) return ''
  return `Preço vs. ${a.amostra} lançamentos recentes pagos de ${a.genero || 'todos os gêneros'} (${a.anoMin}-${a.anoMax}): 25% = US$ ${a.p25.toFixed(2)}, mediana = US$ ${a.mediana.toFixed(2)}, 75% = US$ ${a.p75.toFixed(2)}. Veredito: ${{ gratis: 'Jogo gratuito', abaixo: 'Abaixo do mercado', acima: 'Acima do mercado', dentro: 'Dentro do mercado' }[a.veredito.tipo]}.`
    + (a.bemVizinhos !== null ? ` Jogos com preço parecido: ${pct(a.bemVizinhos)} bem avaliados (geral: ${pct(a.bemGeral)}).` : '')
}
