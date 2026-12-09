// Dados fictícios usados enquanto a API de jogos não existe.
// Substitua por chamadas à API (ex.: api.get('/jogos?busca=...')) quando a rota estiver pronta.
export const JOGOS_DEMO = [
  { id: 1, nome: 'Crônicas de Aetheria', generos: ['RPG', 'Aventura'], preco: 59.99, desconto: 0, avaliacao: 94, ano: 2023, plataformas: ['win', 'mac'] },
  { id: 2, nome: 'Neon Drift 2088', generos: ['Corrida', 'Ação'], preco: 24.99, desconto: 40, avaliacao: 87, ano: 2022, plataformas: ['win'] },
  { id: 3, nome: 'Pequena Fazenda Estelar', generos: ['Simulação', 'Indie'], preco: 14.99, desconto: 0, avaliacao: 97, ano: 2021, plataformas: ['win', 'mac', 'linux'] },
  { id: 4, nome: 'Último Bastião', generos: ['Estratégia'], preco: 39.99, desconto: 25, avaliacao: 81, ano: 2020, plataformas: ['win'] },
  { id: 5, nome: 'Eco do Abismo', generos: ['Terror', 'Indie'], preco: 19.99, desconto: 0, avaliacao: 89, ano: 2024, plataformas: ['win', 'linux'] },
  { id: 6, nome: 'Arena dos Titãs', generos: ['Ação', 'Free to Play'], preco: 0, desconto: 0, avaliacao: 72, ano: 2019, plataformas: ['win'] },
  { id: 7, nome: 'Pixel Knights Saga', generos: ['RPG', 'Indie'], preco: 9.99, desconto: 50, avaliacao: 92, ano: 2018, plataformas: ['win', 'mac', 'linux'] },
  { id: 8, nome: 'Império de Vapor', generos: ['Estratégia', 'Simulação'], preco: 29.99, desconto: 0, avaliacao: 85, ano: 2023, plataformas: ['win', 'mac'] },
  { id: 9, nome: 'Rota Sombria', generos: ['Aventura', 'Terror'], preco: 17.99, desconto: 15, avaliacao: 68, ano: 2021, plataformas: ['win'] },
  { id: 10, nome: 'Galáxia Fragmentada', generos: ['Ação', 'RPG'], preco: 49.99, desconto: 30, avaliacao: 90, ano: 2024, plataformas: ['win'] },
  { id: 11, nome: 'Quebra-Cabeça Quântico', generos: ['Puzzle', 'Indie'], preco: 6.99, desconto: 0, avaliacao: 95, ano: 2017, plataformas: ['win', 'mac', 'linux'] },
  { id: 12, nome: 'Liga do Futebol Total', generos: ['Esporte', 'Simulação'], preco: 0, desconto: 0, avaliacao: 58, ano: 2022, plataformas: ['win'] },
]

export const GENEROS = ['Ação', 'Aventura', 'RPG', 'Estratégia', 'Simulação', 'Indie', 'Terror', 'Corrida', 'Puzzle', 'Esporte', 'Free to Play']

// Classificação no estilo das avaliações da Steam.
export function rotuloAvaliacao(nota) {
  if (nota >= 95) return { texto: 'Extremamente positivas', cor: '#66c0f4' }
  if (nota >= 80) return { texto: 'Muito positivas', cor: '#66c0f4' }
  if (nota >= 70) return { texto: 'Ligeiramente positivas', cor: '#66c0f4' }
  if (nota >= 40) return { texto: 'Neutras', cor: '#b9a074' }
  return { texto: 'Negativas', cor: '#a34c25' }
}

// Gera uma "capa" em gradiente a partir do nome (sem imagens externas).
export function capa(nome) {
  let h = 0
  for (const c of nome) h = (h * 31 + c.charCodeAt(0)) % 360
  return `linear-gradient(135deg, hsl(${h} 55% 35%), hsl(${(h + 60) % 360} 60% 15%))`
}
