// Ícones e nomes de gêneros e plataformas, usados em todas as telas.

export const ICONE_GENERO = {
  Ação: 'espada',
  Aventura: 'bussola',
  RPG: 'escudo',
  Estratégia: 'castelo',
  Simulação: 'fabrica',
  Indie: 'coracao',
  Casual: 'cafe',
  Esporte: 'trofeu',
  Corrida: 'bandeira',
  'Free to Play': 'presente',
  MMO: 'globo',
  'Early Access': 'ferramenta',
  Terror: 'fantasma',
  Puzzle: 'quebra-cabeca',
}

export const iconeGenero = (genero) => ICONE_GENERO[genero] ?? 'controle'

export const PLATAFORMAS = {
  win: { nome: 'Windows', curto: 'Win', icone: 'windows' },
  mac: { nome: 'macOS', curto: 'Mac', icone: 'notebook' },
  linux: { nome: 'Linux', curto: 'Linux', icone: 'terminal' },
}
