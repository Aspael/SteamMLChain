// Insights em linguagem simples a partir dos resultados (previsão e comparação),
// simulações "e se...?" e o texto de contexto enviado ao chat de insights.
import { PLATAFORMAS } from './catalogo'
import { rotuloAvaliacao } from './dadosDemo'
import { formatarPreco } from './moeda'

const pp = (v) => `${v >= 0 ? '+' : ''}${v.toFixed(1)} pp`
const pct = (p) => `${Math.round(p * 100)}%`
const nomesPlataformas = (lista) => lista.map((p) => PLATAFORMAS[p]?.nome ?? p).join(', ')

// O que cada fator significa, para explicar o "por quê".
export const EXPLICA_FATOR = {
  Gêneros: 'a combinação de gêneros escolhida',
  Preço: 'o preço',
  Plataformas: 'as plataformas em que o jogo sai',
  Conquistas: 'a quantidade de conquistas',
  Multiplayer: 'ter (ou não) multiplayer',
  'Classificação etária': 'a classificação etária',
  'Ano de lançamento': 'o ano de lançamento',
}

// ---------------- Previsão ----------------

// Variações do jogo descrito para testar no modelo. `mudanca` usa os campos da requisição.
export function cenariosParaTestar(corpo) {
  const c = []
  const faltam = ['win', 'mac', 'linux'].filter((p) => !corpo.plataformas.includes(p))
  if (faltam.length) {
    c.push({ nome: `Lançar também para ${nomesPlataformas(faltam)}`, icone: 'monitor', mudanca: { plataformas: ['win', 'mac', 'linux'] } })
  }
  c.push(corpo.multiplayer
    ? { nome: 'Tirar o multiplayer', icone: 'usuario', mudanca: { multiplayer: false } }
    : { nome: 'Adicionar multiplayer', icone: 'usuarios', mudanca: { multiplayer: true } })
  if (corpo.preco > 0) {
    c.push({ nome: `Cortar o preço pela metade (${formatarPreco(corpo.preco / 2)})`, icone: 'etiqueta', mudanca: { preco: Math.round((corpo.preco / 2) * 100) / 100 } })
    c.push({ nome: 'Tornar gratuito', icone: 'presente', mudanca: { preco: 0 } })
  } else {
    c.push({ nome: `Cobrar ${formatarPreco(9.99)}`, icone: 'etiqueta', mudanca: { preco: 9.99 } })
  }
  if (corpo.conquistas < 30) c.push({ nome: 'Ter 50 conquistas', icone: 'trofeu', mudanca: { conquistas: 50 } })
  if (corpo.idade_minima >= 17) c.push({ nome: 'Classificação livre', icone: 'usuario', mudanca: { idade_minima: 0 } })
  if (corpo.generos.length > 1) {
    corpo.generos.slice(0, 3).forEach((g) => c.push({
      nome: `Sem o gênero ${g}`, icone: 'filtro', mudanca: { generos: corpo.generos.filter((x) => x !== g) },
    }))
  }
  return c
}

// Roda cada cenário no modelo (`prever` = função que recebe o corpo e devolve { probabilidade }).
export async function simularCenarios(corpo, probBase, prever) {
  const cenarios = cenariosParaTestar(corpo)
  const resultados = await Promise.all(cenarios.map(async (c) => {
    try {
      const r = await prever({ ...corpo, ...c.mudanca })
      return { ...c, probabilidade: r.probabilidade, delta: (r.probabilidade - probBase) * 100 }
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
    titulo: 'Como ler o número',
    texto: `${pct(p)} quer dizer que, para jogos com esse perfil, o modelo espera que cerca de ${emDez} em cada 10 cheguem a 80% ou mais de avaliações positivas.`,
  })

  const positivos = resultado.fatores.filter((f) => f.valor > 0.5).sort((a, b) => b.valor - a.valor)
  const negativos = resultado.fatores.filter((f) => f.valor < -0.5).sort((a, b) => a.valor - b.valor)
  if (positivos.length) {
    const f = positivos[0]
    lista.push({
      tipo: 'positivo', icone: 'joinha',
      titulo: `Ponto forte: ${f.nome}`,
      texto: `Comparado a um jogo típico do dataset, ${EXPLICA_FATOR[f.nome] ?? f.nome} soma ${pp(f.valor)} à chance.`
        + (positivos.length > 1 ? ` Também ajudam: ${positivos.slice(1, 3).map((x) => `${x.nome} (${pp(x.valor)})`).join(', ')}.` : ''),
    })
  }
  if (negativos.length) {
    const f = negativos[0]
    lista.push({
      tipo: 'negativo', icone: 'alvo',
      titulo: `Ponto de atenção: ${f.nome}`,
      texto: `${(EXPLICA_FATOR[f.nome] ?? f.nome).replace(/^./, (c) => c.toUpperCase())} tira ${pp(f.valor).replace('-', '')} da chance em relação a um jogo típico.`
        + (negativos.length > 1 ? ` Também pesam contra: ${negativos.slice(1, 3).map((x) => `${x.nome} (${pp(x.valor)})`).join(', ')}.` : ''),
    })
  }

  const melhor = cenarios[0]
  if (melhor && melhor.delta >= 0.5) {
    lista.push({
      tipo: 'dica', icone: 'lampada',
      titulo: 'O que mais aumentaria a chance',
      texto: `${melhor.nome}: a chance iria de ${pct(p)} para ${pct(melhor.probabilidade)} (${pp(melhor.delta)}).`,
    })
  } else if (cenarios.length) {
    lista.push({
      tipo: 'dica', icone: 'lampada',
      titulo: 'Configuração já equilibrada',
      texto: 'Nenhuma das mudanças simples testadas aumentou a chance de forma relevante.',
    })
  }
  const pior = cenarios[cenarios.length - 1]
  if (pior && pior.delta <= -0.5) {
    lista.push({
      tipo: 'negativo', icone: 'x',
      titulo: 'O que evitar',
      texto: `${pior.nome} derrubaria a chance para ${pct(pior.probabilidade)} (${pp(pior.delta)}).`,
    })
  }
  return lista
}

export function contextoPrevisao(nome, corpo, resultado, cenarios) {
  return [
    'Tela: previsão de avaliação de um jogo (modelo Random Forest; "bem avaliado" = 80%+ de avaliações positivas na Steam).',
    `Jogo: ${nome || 'sem nome'} | gêneros: ${corpo.generos.join(', ')} | plataformas: ${corpo.plataformas.join(', ')} | preço: US$ ${corpo.preco} | ano: ${corpo.ano} | idade mínima: ${corpo.idade_minima} | conquistas: ${corpo.conquistas} | multiplayer: ${corpo.multiplayer ? 'sim' : 'não'}`,
    `Resultado: ${pct(resultado.probabilidade)} de chance de ser bem avaliado.`,
    `Fatores (pontos percentuais vs. jogo típico): ${resultado.fatores.map((f) => `${f.nome} ${pp(f.valor)}`).join('; ')}`,
    cenarios.length ? `Simulações "e se": ${cenarios.map((c) => `${c.nome} -> ${pct(c.probabilidade)} (${pp(c.delta)})`).join('; ')}` : '',
  ].filter(Boolean).join('\n')
}

// Resposta local (modo DEMO) para perguntas sobre a previsão.
export function respostaDemoPrevisao(resultado, cenarios) {
  return (pergunta) => {
    const q = pergunta.toLowerCase()
    const melhores = cenarios.filter((c) => c.delta > 0.5).slice(0, 3)
    if (/melhor|aument|subir|melhorar|mudar|dica|fazer/.test(q)) {
      return melhores.length
        ? `As mudanças que mais aumentam a chance são:\n${melhores.map((c) => `• ${c.nome}: ${pct(c.probabilidade)} (${pp(c.delta)})`).join('\n')}`
        : 'Nenhuma das mudanças testadas aumentou a chance de forma relevante; a configuração atual já está equilibrada.'
    }
    if (/pre[çc]o|caro|barat|gr[aá]tis|gratuito/.test(q)) {
      const f = resultado.fatores.find((x) => x.nome === 'Preço')
      const cs = cenarios.filter((c) => 'preco' in c.mudanca)
      return `O preço ${f.valor >= 0 ? 'ajuda' : 'atrapalha'}: ${pp(f.valor)} em relação a um jogo típico.`
        + (cs.length ? `\n${cs.map((c) => `• ${c.nome}: ${pct(c.probabilidade)} (${pp(c.delta)})`).join('\n')}` : '')
    }
    if (/por ?qu|pesou|fator|motivo|explica/.test(q)) {
      return `O que mais pesou, em pontos percentuais vs. um jogo típico:\n${resultado.fatores.slice(0, 4).map((f) => `• ${f.nome}: ${pp(f.valor)}`).join('\n')}`
    }
    return `A chance estimada é ${pct(resultado.probabilidade)}. O fator mais forte foi ${resultado.fatores[0].nome} (${pp(resultado.fatores[0].valor)}).`
      + (melhores[0] ? ` A melhor mudança testada é "${melhores[0].nome}" (${pp(melhores[0].delta)}).` : '')
  }
}

// ---------------- Comparação de dois jogos ----------------

// Linhas da tabela: `melhor` diz quem vence ('a' | 'b' | null) com base em `valor`.
export function linhasComparacao(a, b, prevA, prevB) {
  const vencedor = (va, vb, maiorMelhor = true) => (va === vb ? null : (va > vb) === maiorMelhor ? 'a' : 'b')
  const linhas = [
    { nome: 'Avaliação real', icone: 'joinha', a: `${a.avaliacao}%`, b: `${b.avaliacao}%`, melhor: vencedor(a.avaliacao, b.avaliacao), dica: '% de avaliações positivas na Steam' },
    { nome: 'Classificação', icone: 'trofeu', a: rotuloAvaliacao(a.avaliacao).texto, b: rotuloAvaliacao(b.avaliacao).texto, melhor: null },
    { nome: 'Preço', icone: 'etiqueta', a: formatarPreco(a.preco), b: formatarPreco(b.preco), melhor: vencedor(a.preco, b.preco, false), dica: 'mais barato vence' },
    { nome: 'Lançamento', icone: 'calendario', a: String(a.ano), b: String(b.ano), melhor: vencedor(a.ano, b.ano), dica: 'mais recente vence' },
    { nome: 'Plataformas', icone: 'monitor', a: nomesPlataformas(a.plataformas), b: nomesPlataformas(b.plataformas), melhor: vencedor(a.plataformas.length, b.plataformas.length), dica: 'mais plataformas vence' },
    { nome: 'Nº de gêneros', icone: 'filtro', a: String(a.generos.length), b: String(b.generos.length), melhor: null },
  ]
  if (prevA && prevB) {
    linhas.push({
      nome: 'Previsão do modelo', icone: 'chip', a: pct(prevA.probabilidade), b: pct(prevB.probabilidade),
      melhor: vencedor(prevA.probabilidade, prevB.probabilidade), dica: 'chance de 80%+ positivas pelo perfil',
    })
  }
  return linhas
}

function leituraModelo(jogo, prev) {
  const bem = jogo.avaliacao >= 80
  const esperado = prev.probabilidade >= 0.5
  if (bem && !esperado) return `${jogo.nome} superou o modelo: o perfil indicava só ${pct(prev.probabilidade)}, mas tem ${jogo.avaliacao}% positivas. A execução (jogabilidade, polimento) fez diferença.`
  if (!bem && esperado) return `${jogo.nome} ficou abaixo do esperado: o perfil indicava ${pct(prev.probabilidade)}, mas tem ${jogo.avaliacao}% positivas.`
  return `${jogo.nome} está em linha com o modelo (${pct(prev.probabilidade)} previsto, ${jogo.avaliacao}% real).`
}

export function insightsComparacao(a, b, prevA, prevB) {
  const lista = []
  const dif = a.avaliacao - b.avaliacao
  if (dif === 0) {
    lista.push({ tipo: 'info', icone: 'balanca', titulo: 'Empate na avaliação', texto: `Os dois têm ${a.avaliacao}% de avaliações positivas.` })
  } else {
    const [m, n] = dif > 0 ? [a, b] : [b, a]
    lista.push({
      tipo: 'positivo', icone: 'trofeu', titulo: `${m.nome} é mais bem avaliado`,
      texto: `${Math.abs(dif)} ${Math.abs(dif) === 1 ? 'ponto' : 'pontos'} à frente (${m.avaliacao}% contra ${n.avaliacao}%).${Math.abs(dif) <= 3 ? ' Diferença pequena: na prática, os dois são bem recebidos de forma parecida.' : ''}`,
    })
  }

  if (a.preco !== b.preco) {
    const [barato, caro] = a.preco < b.preco ? [a, b] : [b, a]
    const texto = barato.avaliacao >= caro.avaliacao
      ? `${barato.nome} é mais barato (${formatarPreco(barato.preco)}) e tem avaliação igual ou melhor: melhor custo-benefício.`
      : `${barato.nome} custa menos (${formatarPreco(barato.preco)} contra ${formatarPreco(caro.preco)}), mas ${caro.nome} é mais bem avaliado.`
    lista.push({ tipo: 'dica', icone: 'etiqueta', titulo: 'Custo-benefício', texto })
  }

  const comuns = a.generos.filter((g) => b.generos.includes(g))
  lista.push({
    tipo: 'info', icone: 'filtro', titulo: 'Gêneros',
    texto: comuns.length
      ? `Têm em comum: ${comuns.join(', ')}. Só ${a.nome}: ${a.generos.filter((g) => !comuns.includes(g)).join(', ') || 'nenhum'}. Só ${b.nome}: ${b.generos.filter((g) => !comuns.includes(g)).join(', ') || 'nenhum'}.`
      : 'Não têm nenhum gênero em comum: são propostas bem diferentes.',
  })

  if (prevA && prevB) {
    lista.push({ tipo: 'info', icone: 'chip', titulo: `Modelo × realidade: ${a.nome}`, texto: leituraModelo(a, prevA) })
    lista.push({ tipo: 'info', icone: 'chip', titulo: `Modelo × realidade: ${b.nome}`, texto: leituraModelo(b, prevB) })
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

export function respostaDemoComparacao(a, b, prevA, prevB) {
  return (pergunta) => {
    const q = pergunta.toLowerCase()
    const [m, n] = a.avaliacao >= b.avaliacao ? [a, b] : [b, a]
    if (/qual.*(melhor|escolh|compr|jog)|vale/.test(q)) {
      return `Pelos números, ${m.nome} tem a melhor avaliação (${m.avaliacao}% contra ${n.avaliacao}%). Se preço pesa para você: ${a.nome} custa ${formatarPreco(a.preco)} e ${b.nome} custa ${formatarPreco(b.preco)}.`
    }
    if (/modelo|previs|esperad/.test(q) && prevA && prevB) {
      return `${leituraModelo(a, prevA)}\n${leituraModelo(b, prevB)}`
    }
    if (/g[eê]nero|parecid|diferen/.test(q)) {
      const comuns = a.generos.filter((g) => b.generos.includes(g))
      return comuns.length ? `Os dois compartilham ${comuns.join(', ')}.` : 'Não compartilham nenhum gênero.'
    }
    return `${m.nome} lidera em avaliação (${m.avaliacao}%). ${a.nome} é de ${a.ano} e ${b.nome} de ${b.ano}.`
  }
}
