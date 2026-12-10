// Price analysis: your price vs. recent releases in the genre.
export default {
  todosGeneros: 'all genres',
  veredito: {
    gratis: 'Free game',
    abaixo: 'Below the market',
    acima: 'Above the market',
    dentro: 'Within the market',
  },
  explicacao: {
    gratis: 'Among recent {genero} releases, {gratuitos} are free. If you charge, the most common range is {p25} to {p75}.',
    abaixo: 'Your price is cheaper than {pct} of recent releases. It may attract buyers, but you might be leaving money on the table: the most common range is {p25} to {p75}.',
    dentro: 'Your price sits in the range of the middle half of recent releases ({p25} to {p75}). It is an amount players of this genre are already used to paying.',
    acima: 'Your price is more expensive than {pct} of recent releases. That can work if the game is big or very polished, but players tend to expect more quality, which often weighs on reviews.',
  },
  titulo: 'Your price vs. recent releases',
  comoFeitaTitulo: 'How this analysis works',
  comoFeita1: 'We take the <b>{total} most recent releases</b> in the <b>{genero}</b> genre in the dataset ({anoMin} to {anoMax}) and look only at the paid ones ({amostra}).',
  todos: 'all',
  comoFeita2: 'The <b>common range</b> is where the middle half of prices sits: 25% of games cost less than its start and 25% cost more than its end.',
  comoFeita3: 'The <b>median</b> is the middle price: half cost less, half cost more.',
  comoFeitaDemo: 'The API is offline, so the analysis uses only the sample games.',
  mediana: 'median',
  voce: 'YOU',
  faixaComum: 'common range: {p25} to {p75}',
  vizinhos: 'Of the {vizinhos} releases priced similarly to yours, <b>{bem}</b> were well rated (genre overall: {geral}).',
}
