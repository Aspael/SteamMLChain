// "LLM falso" do modo demo: responde ao chat no próprio navegador, sem chamar o modelo de IA.
// 1. descobre o tipo da pergunta por palavras-chave (português e inglês);
// 2. escolhe um texto pronto de i18n/*/demo.js e preenche com os 12 jogos de exemplo ou com o
//    resultado que está na tela (o `contexto` montado em servicos/insights.js);
// 3. devolve o roteiro de eventos no mesmo formato da API (ver servicos/orquestrador.js), para o
//    chat e o painel do orquestrador funcionarem igual.
// Só o modelo de IA é simulado: busca de jogos, previsão e comparação continuam usando a API.
import { nomeGenero, t } from '@/i18n'
import { JOGOS_DEMO } from './dadosDemo'
import { nomeFator } from './insights'
import { formatarPreco } from './moeda'
import { recomendarParecidos, similaridade } from './recomendacao'

const d = (chave, dados = {}) => t(`demo.${chave}`, dados)
const normalizar = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
const media = (valores) => valores.reduce((a, b) => a + b, 0) / valores.length
const nomesGeneros = (generos) => generos.map(nomeGenero).join(', ')

// ---------- Entender a pergunta (texto já em minúsculas e sem acento) ----------
const GENEROS = {
  Ação: /\b(acao|action)\b/,
  Aventura: /\b(aventuras?|adventures?)\b/,
  RPG: /\brpgs?\b/,
  Estratégia: /\b(estrategias?|strategy)\b/,
  Simulação: /\b(simulacao|simulador(es)?|simulation|simulators?)\b/,
  Indie: /\bindies?\b/,
  'Free to Play': /\b(gratis|gratuitos?|free)\b/,
  Puzzle: /\b(puzzles?|quebra-cabecas?)\b/,
  Casual: /\bcasua(l|is)\b/,
  Esporte: /\b(esportes?|sports?)\b/,
  Corrida: /\b(corridas?|racing)\b/,
  MMO: /\bmmos?\b/,
  Terror: /\b(terror|horror)\b/,
  'Early Access': /\b(early access|acesso antecipado)\b/,
}
const JOGOS = {
  'Elden Ring': /\belden\b/,
  'Stardew Valley': /stardew/,
  'Hollow Knight': /hollow knight/,
  Hades: /\bhades\b/,
  'The Witcher 3: Wild Hunt': /witcher/,
  'Dota 2': /\bdota\b/,
  'Counter-Strike 2': /counter.?strike|\bcs ?2\b/,
  Terraria: /terraria/,
  "Sid Meier's Civilization VI": /civilization|\bciv\b/,
  'Portal 2': /\bportal\b/,
  'Cyberpunk 2077': /cyberpunk/,
  'Slay the Spire': /slay the spire/,
}
const INTENCOES = {
  parecidos: /parecid|similar|semelhante|gostei|\bliked?\b|recomend|recommend|o que.*jogar|should i play|sucesso|successful/,
  preco: /preco|price|custa|\bcost|barat|cheap|\bcaro|expensive/,
  mudar: /\bmud|aument|melhorar|\bchange|raise|improve|increase/,
  previsao: /\btende|\btend\b|chance|\bprever|previs|predict|probab/,
  comum: /em comum|in common|semelhanca/,
  modelo: /modelo|\bmodel\b|errou|acertou|wrong/,
  comparar: /compar|\bversus\b|\bvs\b|diferenca|difference/,
  ranking: /melhor|bem avaliad|\bbest\b|\btop\b|\brated\b|avaliac|rating/,
  saudacao: /^(oi|ola|hi|hello|hey|bom dia|boa tarde|boa noite|good (morning|afternoon|evening))\b/,
}
const quer = (texto, intencao) => INTENCOES[intencao].test(texto)
const achar = (mapa, texto) => Object.keys(mapa).filter((nome) => mapa[nome].test(texto))

// ---------- Ler o contexto da tela (contextoPrevisao / contextoComparacao) ----------
const separar = (s = '') => s.split(',').map((x) => x.trim()).filter(Boolean)

function lerPrevisao(contexto) {
  const jogo = contexto.match(/\| gêneros: (.*?) \| plataformas: .*? \| preço: US\$ ([\d.]+)/)
  const pct = contexto.match(/^Resultado: (\d+)%/m)
  if (!jogo || !pct) return null
  const linha = (inicio) => contexto.split('\n').find((l) => l.startsWith(inicio)) ?? ''
  const fatores = [...linha('Fatores').replace(/^.*?\): /, '').matchAll(/([^;]+?) ([+-][\d.]+) pp/g)]
    .map(([, nome, valor]) => ({ nome: nome.trim(), valor: Number(valor) }))
  const cenarios = [...linha('Simulações').replace(/^.*?": /, '').matchAll(/([^;]+?) -> (\d+)% \(([+-][\d.]+) pp\)/g)]
    .map(([, nome, para, delta]) => ({ nome: nome.trim(), para: Number(para), delta: Number(delta) }))
  return { generos: separar(jogo[1]), preco: Number(jogo[2]), pct: Number(pct[1]), fatores, cenarios }
}

function lerComparacao(contexto) {
  const ler = (letra) => {
    const linha = contexto.split('\n').find((l) => l.startsWith(`Jogo ${letra}: `)) ?? ''
    const m = linha.match(/^Jogo .: (.*) \| avaliação real: ([\d.]+)% positivas \| preço: US\$ ([\d.]+) \| ano: .*? \| gêneros: (.*?) \| plataformas: /)
    const previsao = linha.match(/previsão do modelo: (\d+)%$/)
    return m && {
      nome: m[1], avaliacao: Number(m[2]), preco: Number(m[3]), generos: separar(m[4]), previsao: previsao ? Number(previsao[1]) : null,
    }
  }
  const a = ler('A')
  const b = ler('B')
  return a && b ? { a, b } : null
}

// ---------- Pedaços das respostas ----------
const metrica = (chave, valor, tom = 'neutro') => ({ rotulo: d(`metricas.${chave}`), valor: String(valor), tom })
const tarefa = (agente, ferramenta, texto, titulo, itens) => ({ agente, ferramenta, texto, titulo, itens })
const tomNota = (nota) => (nota >= 80 ? 'bom' : nota < 70 ? 'ruim' : 'neutro')
const sinal = (v) => `${v >= 0 ? '+' : ''}${v.toFixed(1)} pp`
const itemJogo = (j) => d('itemJogo', { nome: j.nome, avaliacao: j.avaliacao, preco: formatarPreco(j.preco), generos: nomesGeneros(j.generos) })
const listar = (jogos) => jogos.map(itemJogo).join('\n')
const porNota = (jogos) => [...jogos].sort((a, b) => b.avaliacao - a.avaliacao)
const comAlgum = (generos) => JOGOS_DEMO.filter((j) => j.generos.some((g) => generos.includes(g)))

function resumir(jogos) {
  const pagos = jogos.filter((j) => j.preco > 0)
  return {
    n: jogos.length,
    nota: media(jogos.map((j) => j.avaliacao)),
    preco: pagos.length ? media(pagos.map((j) => j.preco)) : 0,
  }
}
const metricasDe = (r) => [
  metrica('jogos', r.n),
  metrica('avaliacao', `${r.nota.toFixed(1)}%`, tomNota(r.nota)),
  ...(r.preco ? [metrica('preco', formatarPreco(r.preco))] : []), // grupo só com jogos gratuitos não tem média
]

// Grupo citado na pergunta (gêneros) ou todos os exemplos.
function escolherGrupo(generos) {
  return generos.length
    ? { jogos: comAlgum(generos), alvo: nomesGeneros(generos) }
    : { jogos: JOGOS_DEMO, alvo: d('todos') }
}
const tarefaGrupo = (alvo, jogos, agente = 'agente_dados', ferramenta = 'estatisticas') => (
  tarefa(agente, ferramenta, d('tarefas.grupo', { alvo }), d('titulos.grupo', { alvo }), metricasDe(resumir(jogos)))
)
const semExemplos = (generos) => ({ tarefas: [], texto: d('semGenero', { alvo: nomesGeneros(generos) }) })

// ---------- Respostas: cada uma devolve { tarefas, texto } ----------
function parecidosCom(base) {
  const jogos = recomendarParecidos(base, JOGOS_DEMO.length)
    .filter((r) => r.jogo.nome !== base.nome && r.motivo.length)
    .slice(0, 3)
    .map((r) => r.jogo)
  if (!jogos.length) return { tarefas: [], texto: d('semParecidos', { nome: base.nome }) }
  const semelhanca = Math.round(media(jogos.map((j) => similaridade(base, j))) * 100)
  return {
    tarefas: [tarefa('agente_recomendacao', 'analisar_recomendacoes', d('tarefas.parecidos', { nome: base.nome }), d('titulos.parecidos', { nome: base.nome }), [
      metrica('similaridade', `${semelhanca}%`), ...metricasDe(resumir(jogos)).slice(1),
    ])],
    texto: d('parecidos', { nome: base.nome, generos: nomesGeneros(base.generos), lista: listar(jogos), primeiro: jogos[0].nome }),
  }
}

function ranking(generos) {
  const { jogos, alvo } = escolherGrupo(generos)
  const melhores = porNota(jogos).slice(0, 4)
  return {
    tarefas: [tarefaGrupo(alvo, jogos, 'agente_dados', 'buscar_jogos')],
    texto: d('ranking', { alvo, lista: listar(melhores), primeiro: melhores[0].nome, avaliacao: melhores[0].avaliacao }),
  }
}

function precos(generos) {
  const { jogos, alvo } = escolherGrupo(generos)
  const pagos = jogos.filter((j) => j.preco > 0).sort((a, b) => a.preco - b.preco)
  const tarefas = [tarefaGrupo(alvo, jogos)]
  if (!pagos.length) return { tarefas, texto: d('soGratuitos', { alvo, lista: listar(jogos) }) }
  const [barato, caro] = [pagos[0], pagos.at(-1)]
  return {
    tarefas,
    texto: d('precos', {
      alvo, media: formatarPreco(resumir(jogos).preco),
      barato: barato.nome, min: formatarPreco(barato.preco), caro: caro.nome, max: formatarPreco(caro.preco),
    }),
  }
}

function compararGeneros([generoA, generoB]) {
  const [ga, gb] = [escolherGrupo([generoA]), escolherGrupo([generoB])]
  const [ra, rb] = [resumir(ga.jogos), resumir(gb.jogos)]
  const dif = (ra.nota - rb.nota).toFixed(1)
  return {
    tarefas: [tarefaGrupo(ga.alvo, ga.jogos), tarefaGrupo(gb.alvo, gb.jogos, 'agente_recomendacao', 'metricas_do_mercado')],
    texto: d('generos', {
      a: ga.alvo, notaA: ra.nota.toFixed(1), precoA: formatarPreco(ra.preco), nA: ra.n,
      b: gb.alvo, notaB: rb.nota.toFixed(1), precoB: formatarPreco(rb.preco), nB: rb.n,
      conclusao: Number(dif) === 0
        ? d('generosEmpate')
        : d('generosMelhor', { nome: dif > 0 ? ga.alvo : gb.alvo, dif: dif.replace('-', '') }),
    }),
  }
}

function compararJogos(a, b) {
  const empate = a.avaliacao === b.avaliacao
  const [melhor, outro] = (empate ? a.preco <= b.preco : a.avaliacao > b.avaliacao) ? [a, b] : [b, a]
  const conclusao = empate
    ? (a.preco === b.preco ? 'valeIgual' : 'valeEmpate')
    : (melhor.preco <= outro.preco ? 'valeClaro' : 'valeDepende')
  return {
    tarefas: [tarefa('agente_dados', 'buscar_jogos', d('tarefas.comparar', { a: a.nome, b: b.nome }), d('titulos.comparar', { a: a.nome, b: b.nome }),
      [a, b].map((j) => ({ rotulo: j.nome, valor: `${j.avaliacao}%`, tom: tomNota(j.avaliacao) })))],
    texto: d('vale', {
      a: a.nome, notaA: a.avaliacao, precoA: formatarPreco(a.preco), b: b.nome, notaB: b.avaliacao, precoB: formatarPreco(b.preco),
      conclusao: d(conclusao, { melhor: melhor.nome, outro: outro.nome }),
    }),
  }
}

function emComum(a, b) {
  const comuns = a.generos.filter((g) => b.generos.includes(g))
  return {
    tarefas: [tarefa('agente_recomendacao', 'buscar_similares', d('tarefas.comum', { a: a.nome, b: b.nome }), d('titulos.comparar', { a: a.nome, b: b.nome }), [
      metrica('comuns', comuns.length), metrica('similaridade', `${Math.round(similaridade(a, b) * 100)}%`),
    ])],
    texto: d('comum', {
      a: a.nome, b: b.nome, generosA: nomesGeneros(a.generos), generosB: nomesGeneros(b.generos),
      conclusao: comuns.length ? d('comumSim', { generos: nomesGeneros(comuns) }) : d('comumNao'),
    }),
  }
}

function modeloAcertou(a, b) {
  const linha = (j) => {
    if (j.previsao === null) return d('modeloSem', { nome: j.nome })
    const acertou = (j.avaliacao >= 80) === (j.previsao >= 50)
    return d(acertou ? 'modeloAcertou' : 'modeloErrou', { nome: j.nome, previsao: j.previsao, avaliacao: j.avaliacao })
  }
  return {
    tarefas: [tarefa('agente_modelo', 'prever_bem_avaliado', d('tarefas.modelo'), d('titulos.modelo'),
      [a, b].filter((j) => j.previsao !== null).map((j) => ({ rotulo: j.nome, valor: `${j.previsao}%`, tom: j.previsao >= 50 ? 'bom' : 'ruim' })))],
    texto: d('modelo', { a: linha(a), b: linha(b) }),
  }
}

// --- Chat da tela de Previsão ---
function sobrePrevisao(texto, jogo) {
  const alvo = nomesGeneros(jogo.generos)
  const exemplos = comAlgum(jogo.generos)

  if (quer(texto, 'parecidos')) {
    if (!exemplos.length) return semExemplos(jogo.generos)
    return {
      tarefas: [tarefaGrupo(alvo, exemplos, 'agente_recomendacao', 'buscar_similares')],
      texto: d('previsaoParecidos', { generos: alvo, lista: listar(porNota(exemplos).slice(0, 4)) }),
    }
  }

  if (quer(texto, 'preco')) {
    const referencia = exemplos.length ? resumir(exemplos).preco : 0
    if (!referencia) return semExemplos(jogo.generos)
    const leitura = jogo.preco === 0 ? 'precoGratis'
      : jogo.preco > referencia * 1.3 ? 'precoAcima'
        : jogo.preco < referencia * 0.7 ? 'precoAbaixo' : 'precoNaFaixa'
    return {
      tarefas: [tarefa('agente_dados', 'estatisticas', d('tarefas.grupo', { alvo }), d('titulos.preco'), [
        metrica('seuPreco', formatarPreco(jogo.preco)), metrica('preco', formatarPreco(referencia)),
      ])],
      texto: d('previsaoPreco', { preco: formatarPreco(jogo.preco), media: formatarPreco(referencia), conclusao: d(leitura) }),
    }
  }

  const tarefas = [tarefa('agente_modelo', 'explicar_fatores', d('tarefas.fatores'), d('titulos.previsao'), [
    metrica('chance', `${jogo.pct}%`, jogo.pct >= 60 ? 'bom' : jogo.pct < 45 ? 'ruim' : 'neutro'),
  ])]

  if (quer(texto, 'mudar')) {
    const ganhos = jogo.cenarios.filter((c) => c.delta >= 0.5).slice(0, 3)
    if (!ganhos.length) return { tarefas, texto: d('previsaoEquilibrada', { pct: jogo.pct }) }
    const lista = ganhos.map((c) => d('itemCenario', { nome: c.nome, para: c.para, delta: sinal(c.delta) })).join('\n')
    return { tarefas, texto: d('previsaoMudar', { pct: jogo.pct, lista }) }
  }

  // Padrão desta tela: explicar o resultado.
  const listarFatores = (fatores) => fatores.slice(0, 3)
    .map((f) => d('itemFator', { nome: nomeFator(f.nome), valor: sinal(f.valor) })).join('\n') || d('nenhumFator')
  return {
    tarefas,
    texto: d('previsaoPorque', {
      pct: jogo.pct, emDez: Math.round(jogo.pct / 10),
      sobe: listarFatores(jogo.fatores.filter((f) => f.valor > 0).sort((a, b) => b.valor - a.valor)),
      desce: listarFatores(jogo.fatores.filter((f) => f.valor < 0).sort((a, b) => a.valor - b.valor)),
    }),
  }
}

// --- Chat da tela de Comparar ---
function sobreComparacao(texto, { a, b }) {
  const citou = (j) => texto.includes(normalizar(j.nome))
  if (quer(texto, 'comum')) return emComum(a, b)
  if (quer(texto, 'parecidos')) return parecidosCom(citou(b) && !citou(a) ? b : a)
  if (quer(texto, 'modelo') || quer(texto, 'previsao')) return modeloAcertou(a, b)
  return compararJogos(a, b)
}

// --- Chat geral (página dos agentes) ---
function geral(texto) {
  const jogos = achar(JOGOS, texto).map((nome) => JOGOS_DEMO.find((j) => j.nome === nome))
  if (jogos.length >= 2) return quer(texto, 'comum') ? emComum(jogos[0], jogos[1]) : compararJogos(jogos[0], jogos[1])
  if (jogos.length === 1) {
    const [j] = jogos
    if (quer(texto, 'parecidos')) return parecidosCom(j)
    return {
      tarefas: [tarefa('agente_dados', 'buscar_jogos', d('tarefas.jogo', { nome: j.nome }), j.nome, [
        metrica('nota', `${j.avaliacao}%`, tomNota(j.avaliacao)), metrica('precoJogo', formatarPreco(j.preco)), metrica('ano', j.ano),
      ])],
      texto: d('jogo', { nome: j.nome, item: itemJogo(j), ano: j.ano }),
    }
  }

  const citados = achar(GENEROS, texto)
  const generos = citados.filter((g) => comAlgum([g]).length)
  if (citados.length && !generos.length) return semExemplos(citados)
  if (quer(texto, 'previsao')) {
    const grupo = escolherGrupo(generos)
    const r = resumir(grupo.jogos)
    return {
      tarefas: [tarefaGrupo(grupo.alvo, grupo.jogos)],
      texto: d('previsaoGeral', { alvo: grupo.alvo, nota: r.nota.toFixed(1), media: formatarPreco(r.preco) }),
    }
  }
  if (generos.length >= 2 && quer(texto, 'comparar')) return compararGeneros(generos)
  if (quer(texto, 'preco')) return precos(generos)
  if (generos.length || quer(texto, 'ranking')) return ranking(generos)
  if (quer(texto, 'parecidos')) {
    return { tarefas: ranking([]).tarefas, texto: d('jogoDesconhecido', { lista: listar(porNota(JOGOS_DEMO).slice(0, 3)) }) }
  }
  return { tarefas: [], texto: d(quer(texto, 'saudacao') ? 'saudacao' : 'ajuda') }
}

function responder(pergunta, contexto) {
  const texto = normalizar(pergunta)
  const previsao = contexto.startsWith('Tela: previsão') ? lerPrevisao(contexto) : null
  if (previsao) return sobrePrevisao(texto, previsao)
  const comparacao = contexto.startsWith('Tela: comparação') ? lerComparacao(contexto) : null
  return comparacao ? sobreComparacao(texto, comparacao) : geral(texto)
}

// ---------- Roteiro de eventos: [[atraso em ms, evento], ...] ----------
export function roteiroDemo(pergunta, contexto = '') {
  const { tarefas, texto } = responder(pergunta, contexto)
  const resposta = `${texto}\n\n---\n${d('nota')}`
  const atlas = 'agente_supervisor'
  const conversa = Math.random().toString(16).slice(2, 10)
  let sequencia = 0
  const envelope = (de, para, tipo, conteudo) => {
    sequencia += 1
    return [0, {
      tipo: 'envelope',
      agente: de,
      envelope: {
        id: `demo-${conversa}-${sequencia}`, conversa, sequencia, de, para, tipo, modelo: 'demo',
        criado_em: new Date().toISOString(), status: 'ok', isolado: false,
        conteudo: { texto: conteudo, caracteres: conteudo.length, truncado: false },
      },
    }]
  }
  const entendimento = d('entendimento', { pergunta })
  return [
    [150, { tipo: 'agente_inicio', agente: atlas, detalhe: d('lendo') }],
    envelope('usuario', atlas, 'pergunta', pergunta),
    [350, { tipo: 'ferramenta', agente: atlas, ferramenta: 'definir_plano', detalhe: d('escolhendo') }],
    // Sem tarefas não há plano: o painel diria "pergunta fora do tema", o que nem sempre é verdade.
    ...(tarefas.length ? [[450, {
      tipo: 'plano', agente: atlas, entendimento, analise_cruzada: false,
      tarefas: tarefas.map((x) => ({ agente: x.agente, funcao: t(`orquestrador.agentes.${x.agente}.funcao`), tarefa: x.texto })),
    }], envelope(atlas, 'equipe', 'plano', entendimento)] : []),
    ...tarefas.flatMap((x) => [
      [250, { tipo: 'roteamento', agente: atlas, destino: x.agente, detalhe: x.texto }],
      envelope(atlas, x.agente, 'tarefa', x.texto),
      [250, { tipo: 'agente_inicio', agente: x.agente, detalhe: x.texto }],
      [400, { tipo: 'ferramenta', agente: x.agente, ferramenta: x.ferramenta, detalhe: d('usandoExemplos') }],
      ...(x.itens.length ? [[500, { tipo: 'metricas', agente: x.agente, titulo: x.titulo, itens: x.itens }]] : []),
      envelope(x.agente, atlas, 'resultado', x.itens.map((i) => `${i.rotulo}: ${i.valor}`).join('; ')),
      [250, { tipo: 'agente_fim', agente: x.agente, detalhe: d('entregou') }],
    ]),
    [300, { tipo: 'ferramenta', agente: atlas, ferramenta: 'consolidar', detalhe: d('montando') }],
    envelope(atlas, 'usuario', 'resposta', resposta),
    [500, { tipo: 'agente_fim', agente: atlas, detalhe: d('pronto') }],
    [50, { tipo: 'resposta', texto: resposta }],
  ]
}
