// Insights em linguagem simples a partir dos resultados (previsão e comparação),
// simulações "e se...?" e o texto de contexto enviado ao chat de insights.
// Os textos vêm de i18n/*/insights.js. As funções devolvem texto no idioma atual: chamadas dentro de
// um computed (ou do template), reagem à troca de idioma.
import { nomeGenero, t } from '@/i18n'
import { PLATAFORMAS } from './catalogo'
import { rotuloAvaliacao } from './dadosDemo'
import { formatarPreco } from './moeda'

const pp = (v) => `${v >= 0 ? '+' : ''}${v.toFixed(1)} pp`
const pct = (p) => `${Math.round(p * 100)}%`
const nomesPlataformas = (lista) => lista.map((p) => PLATAFORMAS[p]?.nome ?? p).join(', ')

const nomesGeneros = (lista) => lista.map(nomeGenero).join(', ')

// Nome exibido de um fator do modelo (a API devolve o nome em português, que serve de chave).
const traduzir = (grupo, nome) => {
  const chave = `insights.${grupo}.${nome}`
  const texto = t(chave)
  return texto === chave ? nome : texto
}
export const nomeFator = (nome) => traduzir('fatores', nome)
// O que cada fator significa, para explicar o "por quê".
export const explicaFator = (nome) => traduzir('explica', nome)

// ---------------- Previsão ----------------

// Um cenário guarda a chave do texto e calcula o `nome` na hora (getter): mesmo salvo num ref,
// o nome acompanha a troca de idioma.
function cenario(chave, icone, mudanca, params = () => ({})) {
  return { chave, icone, mudanca, get nome() { return t(`insights.cenarios.${chave}`, params()) } }
}

// Variações do jogo descrito para testar no modelo. `mudanca` usa os campos da requisição.
export function cenariosParaTestar(corpo) {
  const c = []
  const faltam = ['win', 'mac', 'linux'].filter((p) => !corpo.plataformas.includes(p))
  if (faltam.length) {
    c.push(cenario('plataformas', 'monitor', { plataformas: ['win', 'mac', 'linux'] }, () => ({ plataformas: nomesPlataformas(faltam) })))
  }
  c.push(corpo.multiplayer
    ? cenario('tirarMultiplayer', 'usuario', { multiplayer: false })
    : cenario('adicionarMultiplayer', 'usuarios', { multiplayer: true }))
  if (corpo.preco > 0) {
    c.push(cenario('metadePreco', 'etiqueta', { preco: Math.round((corpo.preco / 2) * 100) / 100 }, () => ({ preco: formatarPreco(corpo.preco / 2) })))
    c.push(cenario('gratuito', 'presente', { preco: 0 }))
  } else {
    c.push(cenario('cobrar', 'etiqueta', { preco: 9.99 }, () => ({ preco: formatarPreco(9.99) })))
  }
  if (corpo.conquistas < 30) c.push(cenario('conquistas', 'trofeu', { conquistas: 50 }))
  if (corpo.idade_minima >= 17) c.push(cenario('livre', 'usuario', { idade_minima: 0 }))
  if (corpo.generos.length > 1) {
    corpo.generos.slice(0, 3).forEach((g) => c.push(
      cenario('semGenero', 'filtro', { generos: corpo.generos.filter((x) => x !== g) }, () => ({ genero: nomeGenero(g) })),
    ))
  }
  return c
}

// Roda cada cenário no modelo (`prever` = função que recebe o corpo e devolve { probabilidade }).
export async function simularCenarios(corpo, probBase, prever) {
  const cenarios = cenariosParaTestar(corpo)
  const resultados = await Promise.all(cenarios.map(async (c) => {
    try {
      const r = await prever({ ...corpo, ...c.mudanca })
      // Object.assign (e não spread) para manter o getter `nome`.
      return Object.assign(c, { probabilidade: r.probabilidade, delta: (r.probabilidade - probBase) * 100 })
    } catch {
      return null
    }
  }))
  return resultados.filter(Boolean).sort((a, b) => b.delta - a.delta)
}

export function insightsPrevisao(resultado, cenarios = []) {
  const lista = []
  const p = resultado.probabilidade
  const emDez = Math.round(p * 10)
  lista.push({
    tipo: 'info', icone: 'info',
    titulo: t('insights.previsao.comoLerTitulo'),
    texto: t('insights.previsao.comoLer', { pct: pct(p), emDez }),
  })

  const positivos = resultado.fatores.filter((f) => f.valor > 0.5).sort((a, b) => b.valor - a.valor)
  const negativos = resultado.fatores.filter((f) => f.valor < -0.5).sort((a, b) => a.valor - b.valor)
  const outros = (fs) => fs.slice(1, 3).map((x) => `${nomeFator(x.nome)} (${pp(x.valor)})`).join(', ')
  if (positivos.length) {
    const f = positivos[0]
    lista.push({
      tipo: 'positivo', icone: 'joinha',
      titulo: t('insights.previsao.forteTitulo', { fator: nomeFator(f.nome) }),
      texto: t('insights.previsao.forte', { explica: explicaFator(f.nome), pp: pp(f.valor) })
        + (positivos.length > 1 ? t('insights.previsao.tambemAjudam', { lista: outros(positivos) }) : ''),
    })
  }
  if (negativos.length) {
    const f = negativos[0]
    lista.push({
      tipo: 'negativo', icone: 'alvo',
      titulo: t('insights.previsao.atencaoTitulo', { fator: nomeFator(f.nome) }),
      texto: t('insights.previsao.atencao', { explica: explicaFator(f.nome).replace(/^./, (c) => c.toUpperCase()), pp: pp(f.valor).replace('-', '') })
        + (negativos.length > 1 ? t('insights.previsao.tambemPesam', { lista: outros(negativos) }) : ''),
    })
  }

  const melhor = cenarios[0]
  if (melhor && melhor.delta >= 0.5) {
    lista.push({
      tipo: 'dica', icone: 'lampada',
      titulo: t('insights.previsao.melhorTitulo'),
      texto: t('insights.previsao.melhor', { cenario: melhor.nome, de: pct(p), para: pct(melhor.probabilidade), pp: pp(melhor.delta) }),
    })
  } else if (cenarios.length) {
    lista.push({
      tipo: 'dica', icone: 'lampada',
      titulo: t('insights.previsao.equilibradaTitulo'),
      texto: t('insights.previsao.equilibrada'),
    })
  }
  const pior = cenarios[cenarios.length - 1]
  if (pior && pior.delta <= -0.5) {
    lista.push({
      tipo: 'negativo', icone: 'x',
      titulo: t('insights.previsao.evitarTitulo'),
      texto: t('insights.previsao.evitar', { cenario: pior.nome, para: pct(pior.probabilidade), pp: pp(pior.delta) }),
    })
  }
  return lista
}

// Contexto enviado aos agentes junto com a pergunta: fica em português (os agentes recebem
// do servidor a instrução de responder no idioma do site).
export function contextoPrevisao(nome, corpo, resultado, cenarios) {
  return [
    'Tela: previsão de avaliação de um jogo (modelo Random Forest; "bem avaliado" = 80%+ de avaliações positivas na Steam).',
    `Jogo: ${nome || 'sem nome'} | gêneros: ${corpo.generos.join(', ')} | plataformas: ${corpo.plataformas.join(', ')} | preço: US$ ${corpo.preco} | ano: ${corpo.ano} | idade mínima: ${corpo.idade_minima} | conquistas: ${corpo.conquistas} | multiplayer: ${corpo.multiplayer ? 'sim' : 'não'}`,
    `Resultado: ${pct(resultado.probabilidade)} de chance de ser bem avaliado.`,
    `Fatores (pontos percentuais vs. jogo típico): ${resultado.fatores.map((f) => `${f.nome} ${pp(f.valor)}`).join('; ')}`,
    cenarios.length ? `Simulações "e se": ${cenarios.map((c) => `${c.nome} -> ${pct(c.probabilidade)} (${pp(c.delta)})`).join('; ')}` : '',
  ].filter(Boolean).join('\n')
}

// ---------------- Comparação de dois jogos ----------------

// Linhas da tabela: `melhor` diz quem vence ('a' | 'b' | null) com base em `valor`.
export function linhasComparacao(a, b, prevA, prevB) {
  const vencedor = (va, vb, maiorMelhor = true) => (va === vb ? null : (va > vb) === maiorMelhor ? 'a' : 'b')
  const l = (chave) => t(`insights.comparacao.linhas.${chave}`)
  const linhas = [
    { nome: l('avaliacao'), icone: 'joinha', a: `${a.avaliacao}%`, b: `${b.avaliacao}%`, melhor: vencedor(a.avaliacao, b.avaliacao), dica: l('avaliacaoDica') },
    { nome: l('classificacao'), icone: 'trofeu', a: rotuloAvaliacao(a.avaliacao).texto, b: rotuloAvaliacao(b.avaliacao).texto, melhor: null },
    { nome: l('preco'), icone: 'etiqueta', a: formatarPreco(a.preco), b: formatarPreco(b.preco), melhor: vencedor(a.preco, b.preco, false), dica: l('precoDica') },
    { nome: l('lancamento'), icone: 'calendario', a: String(a.ano), b: String(b.ano), melhor: vencedor(a.ano, b.ano), dica: l('lancamentoDica') },
    { nome: l('plataformas'), icone: 'monitor', a: nomesPlataformas(a.plataformas), b: nomesPlataformas(b.plataformas), melhor: vencedor(a.plataformas.length, b.plataformas.length), dica: l('plataformasDica') },
    { nome: l('generos'), icone: 'filtro', a: String(a.generos.length), b: String(b.generos.length), melhor: null },
  ]
  if (prevA && prevB) {
    linhas.push({
      nome: l('previsao'), icone: 'chip', a: pct(prevA.probabilidade), b: pct(prevB.probabilidade),
      melhor: vencedor(prevA.probabilidade, prevB.probabilidade), dica: l('previsaoDica'),
    })
  }
  return linhas
}

function leituraModelo(jogo, prev) {
  const bem = jogo.avaliacao >= 80
  const esperado = prev.probabilidade >= 0.5
  const dados = { nome: jogo.nome, prev: pct(prev.probabilidade), real: jogo.avaliacao }
  if (bem && !esperado) return t('insights.comparacao.superou', dados)
  if (!bem && esperado) return t('insights.comparacao.abaixo', dados)
  return t('insights.comparacao.emLinha', dados)
}

export function insightsComparacao(a, b, prevA, prevB) {
  const c = (chave, dados) => t(`insights.comparacao.${chave}`, dados)
  const lista = []
  const dif = a.avaliacao - b.avaliacao
  if (dif === 0) {
    lista.push({ tipo: 'info', icone: 'balanca', titulo: c('empateTitulo'), texto: c('empate', { avaliacao: a.avaliacao }) })
  } else {
    const [m, n] = dif > 0 ? [a, b] : [b, a]
    const d = Math.abs(dif)
    lista.push({
      tipo: 'positivo', icone: 'trofeu', titulo: c('melhorTitulo', { nome: m.nome }),
      texto: c('melhor', { dif: d, pontos: c(d === 1 ? 'ponto' : 'pontos'), m: m.avaliacao, n: n.avaliacao }) + (d <= 3 ? c('diferencaPequena') : ''),
    })
  }

  if (a.preco !== b.preco) {
    const [barato, caro] = a.preco < b.preco ? [a, b] : [b, a]
    const texto = barato.avaliacao >= caro.avaliacao
      ? c('custoMelhor', { barato: barato.nome, preco: formatarPreco(barato.preco) })
      : c('custoPior', { barato: barato.nome, precoBarato: formatarPreco(barato.preco), precoCaro: formatarPreco(caro.preco), caro: caro.nome })
    lista.push({ tipo: 'dica', icone: 'etiqueta', titulo: c('custoTitulo'), texto })
  }

  const comuns = a.generos.filter((g) => b.generos.includes(g))
  const so = (j) => nomesGeneros(j.generos.filter((g) => !comuns.includes(g))) || c('nenhum')
  lista.push({
    tipo: 'info', icone: 'filtro', titulo: c('generosTitulo'),
    texto: comuns.length
      ? c('generosComuns', { comuns: nomesGeneros(comuns), a: a.nome, soA: so(a), b: b.nome, soB: so(b) })
      : c('semComum'),
  })

  if (prevA && prevB) {
    lista.push({ tipo: 'info', icone: 'chip', titulo: c('modeloTitulo', { nome: a.nome }), texto: leituraModelo(a, prevA) })
    lista.push({ tipo: 'info', icone: 'chip', titulo: c('modeloTitulo', { nome: b.nome }), texto: leituraModelo(b, prevB) })
  }
  return lista
}

export function contextoComparacao(a, b, prevA, prevB) {
  const linha = (j, p) => `${j.nome} | avaliação real: ${j.avaliacao}% positivas | preço: US$ ${j.preco} | ano: ${j.ano} | gêneros: ${j.generos.join(', ')} | plataformas: ${j.plataformas.join(', ')}${p ? ` | previsão do modelo: ${pct(p.probabilidade)}` : ''}`
  return [
    'Tela: comparação de dois jogos da Steam ("bem avaliado" = 80%+ positivas; a previsão do modelo usa só o perfil do jogo).',
    `Jogo A: ${linha(a, prevA)}`,
    `Jogo B: ${linha(b, prevB)}`,
  ].join('\n')
}

