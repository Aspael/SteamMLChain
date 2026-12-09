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
    resumo: 'Descreva um jogo e veja a chance de ele ser bem avaliado, com insights do que mudar.',
    detalhes: [
      'Você informa gêneros, preço, plataformas, ano, conquistas e multiplayer',
      'O Oráculo roda o modelo de ML e mostra o que pesou a favor e contra',
      'Simulações "e se...?" mostram o que aumentaria a chance',
      'Chat para perguntar sobre o resultado',
    ],
  },
  {
    rota: '/ferramentas/comparar',
    imagem: imgComparar,
    nome: 'Comparar dois jogos',
    icone: 'balanca',
    cor: '#66c0f4',
    resumo: 'Coloque dois jogos lado a lado e compare avaliação, preço, ano, gêneros e a previsão do modelo.',
    detalhes: [
      'Busque qualquer jogo do dataset',
      'Veja quem vence em cada métrica',
      'Compare a avaliação real com a previsão do modelo',
      'Chat para perguntar sobre a comparação',
    ],
  },
  {
    rota: '/ferramentas/agentes',
    imagem: imgChat,
    nome: 'Conversar com os agentes',
    icone: 'chat',
    cor: '#a4d007',
    resumo: 'Pergunte em linguagem natural: estatísticas, previsões e recomendações de jogos.',
    detalhes: [
      'O Atlas entende a pergunta e chama o especialista certo',
      'Scout consulta os dados, Oráculo prevê, Nexus recomenda',
      'Acompanhe cada passo no orquestrador',
    ],
  },
  {
    rota: '/jogos',
    imagem: imgExplorar,
    nome: 'Explorar jogos',
    icone: 'banco',
    cor: '#ff8f4d',
    resumo: 'Navegue pelo catálogo, filtre por gênero e veja jogos parecidos com cada um.',
    detalhes: [
      'Busca, filtros e ordenação',
      'Ficha de cada jogo com jogos parecidos (Nexus)',
      'Envie qualquer jogo para a previsão com um clique',
    ],
  },
]
