// Dados de exemplo usados enquanto a API de jogos não existe.
// Preços, descontos e notas são aproximados/ilustrativos (modo DEMO).
// Substitua por chamadas à API (ex.: api.get('/jogos?busca=...')) quando a rota estiver pronta.
//
// Imagens: basta o `appid` da Steam; a capa vem da CDN pública da Steam.
// Se o dataset já tiver uma coluna de imagem (ex.: header_image), mande-a no campo `imagem`.
export const JOGOS_DEMO = [
  { id: 1, appid: 1245620, nome: 'Elden Ring', generos: ['Ação', 'RPG'], preco: 59.99, desconto: 0, avaliacao: 92, ano: 2022, plataformas: ['win'] },
  { id: 2, appid: 413150, nome: 'Stardew Valley', generos: ['Simulação', 'Indie', 'RPG'], preco: 14.99, desconto: 0, avaliacao: 98, ano: 2016, plataformas: ['win', 'mac', 'linux'] },
  { id: 3, appid: 367520, nome: 'Hollow Knight', generos: ['Ação', 'Aventura', 'Indie'], preco: 14.99, desconto: 50, avaliacao: 97, ano: 2017, plataformas: ['win', 'mac', 'linux'] },
  { id: 4, appid: 1145360, nome: 'Hades', generos: ['Ação', 'Indie', 'RPG'], preco: 24.99, desconto: 0, avaliacao: 98, ano: 2020, plataformas: ['win', 'mac'] },
  { id: 5, appid: 292030, nome: 'The Witcher 3: Wild Hunt', generos: ['RPG', 'Aventura'], preco: 39.99, desconto: 80, avaliacao: 96, ano: 2015, plataformas: ['win'] },
  { id: 6, appid: 570, nome: 'Dota 2', generos: ['Estratégia', 'Free to Play'], preco: 0, desconto: 0, avaliacao: 82, ano: 2013, plataformas: ['win', 'mac', 'linux'] },
  { id: 7, appid: 730, nome: 'Counter-Strike 2', generos: ['Ação', 'Free to Play'], preco: 0, desconto: 0, avaliacao: 86, ano: 2012, plataformas: ['win', 'linux'] },
  { id: 8, appid: 105600, nome: 'Terraria', generos: ['Aventura', 'Indie'], preco: 9.99, desconto: 0, avaliacao: 97, ano: 2011, plataformas: ['win', 'mac', 'linux'] },
  { id: 9, appid: 289070, nome: "Sid Meier's Civilization VI", generos: ['Estratégia'], preco: 59.99, desconto: 90, avaliacao: 85, ano: 2016, plataformas: ['win', 'mac', 'linux'] },
  { id: 10, appid: 620, nome: 'Portal 2', generos: ['Puzzle', 'Aventura'], preco: 9.99, desconto: 0, avaliacao: 98, ano: 2011, plataformas: ['win', 'mac', 'linux'] },
  { id: 11, appid: 1091500, nome: 'Cyberpunk 2077', generos: ['RPG', 'Ação'], preco: 59.99, desconto: 50, avaliacao: 83, ano: 2020, plataformas: ['win'] },
  { id: 12, appid: 646570, nome: 'Slay the Spire', generos: ['Estratégia', 'Indie'], preco: 24.99, desconto: 0, avaliacao: 97, ano: 2019, plataformas: ['win', 'mac', 'linux'] },
]

export const GENEROS = ['Ação', 'Aventura', 'RPG', 'Estratégia', 'Simulação', 'Indie', 'Terror', 'Corrida', 'Puzzle', 'Esporte', 'Free to Play']

const CDN_STEAM = 'https://cdn.cloudflare.steamstatic.com/steam/apps'

// tipo: 'header' (460x215) ou 'capsule_616x353'
export function urlImagem(jogo, tipo = 'header') {
  if (jogo.imagem) return jogo.imagem
  if (jogo.appid) return `${CDN_STEAM}/${jogo.appid}/${tipo}.jpg`
  return null
}

// Classificação no estilo das avaliações da Steam.
export function rotuloAvaliacao(nota) {
  if (nota >= 95) return { texto: 'Extremamente positivas', cor: '#66c0f4' }
  if (nota >= 80) return { texto: 'Muito positivas', cor: '#66c0f4' }
  if (nota >= 70) return { texto: 'Ligeiramente positivas', cor: '#66c0f4' }
  if (nota >= 40) return { texto: 'Neutras', cor: '#b9a074' }
  return { texto: 'Negativas', cor: '#a34c25' }
}

// Capa em gradiente gerada a partir do nome (quando não há imagem).
export function capa(nome) {
  let h = 0
  for (const c of nome) h = (h * 31 + c.charCodeAt(0)) % 360
  return `linear-gradient(135deg, hsl(${h} 55% 35%), hsl(${(h + 60) % 360} 60% 15%))`
}
