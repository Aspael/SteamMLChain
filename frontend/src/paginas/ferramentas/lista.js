// Ferramentas disponíveis (usadas no hub /ferramentas e na página inicial).
import imgChat from '@/assets/ferramentas/chat.svg'
import imgComparar from '@/assets/ferramentas/comparar.svg'
import imgExplorar from '@/assets/ferramentas/explorar.svg'
import imgPrevisao from '@/assets/ferramentas/previsao.svg'

export const TOOLS = [
  {
    rota: '/ferramentas/previsao',
    imagem: imgPrevisao,
    nome: 'Previsão de avaliação',
    icone: 'grafico',
    cor: '#b77cf2',
  },
  {
    rota: '/ferramentas/comparar',
    imagem: imgComparar,
    nome: 'Comparar dois jogos',
    icone: 'balanca',
    cor: '#66c0f4',
  },
  {
    rota: '/ferramentas/agentes',
    imagem: imgChat,
    nome: 'Conversar com os agentes',
    icone: 'chat',
    cor: '#a4d007',
  },
  {
    rota: '/jogos',
    imagem: imgExplorar,
    nome: 'Explorar jogos',
    icone: 'banco',
    cor: '#ff8f4d',
  },
]
