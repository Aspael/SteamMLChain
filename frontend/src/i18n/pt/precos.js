// Análise de preço: seu preço x lançamentos recentes do gênero.
export default {
  todosGeneros: 'todos os gêneros',
  veredito: {
    gratis: 'Jogo gratuito',
    abaixo: 'Abaixo do mercado',
    acima: 'Acima do mercado',
    dentro: 'Dentro do mercado',
  },
  explicacao: {
    gratis: 'Entre os lançamentos recentes de {genero}, {gratuitos} são gratuitos. Se você cobrar, a faixa mais comum vai de {p25} a {p75}.',
    abaixo: 'Seu preço é mais barato que {pct} dos lançamentos recentes. Pode atrair compradores, mas talvez você esteja deixando dinheiro na mesa: a faixa mais comum vai de {p25} a {p75}.',
    dentro: 'Seu preço está na faixa em que fica a metade central dos lançamentos recentes ({p25} a {p75}). É um valor que o público desse gênero já está acostumado a pagar.',
    acima: 'Seu preço é mais caro que {pct} dos lançamentos recentes. Isso pode funcionar se o jogo for grande ou muito polido, mas os jogadores tendem a cobrar mais qualidade, o que costuma pesar nas avaliações.',
  },
  // Cartão AnalisePreco
  titulo: 'Seu preço x lançamentos recentes',
  comoFeitaTitulo: 'Como essa análise é feita',
  comoFeita1: 'Pegamos os <b>{total} lançamentos mais recentes</b> do gênero <b>{genero}</b> no dataset ({anoMin} a {anoMax}) e olhamos só os pagos ({amostra}).',
  todos: 'todos',
  comoFeita2: 'A <b>faixa comum</b> é onde fica a metade central dos preços: 25% dos jogos custam menos que o início dela e 25% custam mais que o fim.',
  comoFeita3: 'A <b>mediana</b> é o preço do meio: metade custa menos, metade custa mais.',
  comoFeitaDemo: 'A API está fora do ar, então a análise usa só os jogos de exemplo.',
  mediana: 'mediana',
  voce: 'VOCÊ',
  faixaComum: 'faixa comum: {p25} a {p75}',
  vizinhos: 'Dos {vizinhos} lançamentos com preço parecido com o seu, <b>{bem}</b> foram bem avaliados (no geral do gênero: {geral}).',
}
