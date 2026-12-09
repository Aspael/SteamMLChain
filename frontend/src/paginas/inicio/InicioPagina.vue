<script setup>
import Carrossel from '@/componentes/Carrossel.vue'
import InfoBotao from '@/componentes/InfoBotao.vue'
import JornadaDev from '@/componentes/JornadaDev.vue'
import imgAgentes from '@/assets/como-funciona/agentes.svg'
import imgDados from '@/assets/como-funciona/dados.svg'
import imgInsights from '@/assets/como-funciona/insights.svg'
import imgModelo from '@/assets/como-funciona/modelo.svg'
import { JOGOS_DEMO, urlImagem } from '@/servicos/dadosDemo'

// Capas para a faixa animada do topo (duas fileiras em sentidos opostos; lista duplicada para o loop não ter emenda).
const capas = JOGOS_DEMO.map((j) => ({ nome: j.nome, src: urlImagem(j) }))
const fileiraA = [...capas, ...capas]
const fileiraB = [...capas.slice(6), ...capas.slice(0, 6), ...capas.slice(6), ...capas.slice(0, 6)]

const poderes = [
  { titulo: 'Preço certo', texto: 'Compare seu preço com os lançamentos recentes do seu gênero.' },
  { titulo: 'Chance de agradar', texto: 'Veja a probabilidade de ter 80%+ de avaliações positivas.' },
  { titulo: 'O que ajustar', texto: 'Descubra o que mais ajuda e o que mais atrapalha o seu jogo.' },
]

const comoFunciona = [
  {
    imagem: imgDados,
    rotulo: 'Fase 1 · Os dados',
    titulo: 'Jogos que já foram lançados',
    texto: 'A base são dezenas de milhares de jogos já publicados na Steam: gênero, preço, plataformas, ano de lançamento, conquistas e a porcentagem de avaliações positivas que cada um recebeu dos jogadores.',
  },
  {
    imagem: imgModelo,
    rotulo: 'Fase 2 · O modelo de ML',
    titulo: 'Aprendendo com quem lançou antes',
    texto: 'Um Random Forest (centenas de árvores de decisão) estudou esses jogos e aprendeu quais combinações costumam terminar bem avaliadas. Você descreve o seu jogo e ele compara com tudo o que já aconteceu.',
  },
  {
    imagem: imgInsights,
    rotulo: 'Fase 3 · Preço e insights',
    titulo: 'Seu preço faz sentido?',
    texto: 'Seu preço é comparado com os lançamentos mais recentes do mesmo gênero: se está abaixo, dentro ou acima do que o mercado cobra hoje, e como foram avaliados os jogos com preço parecido. Tudo explicado em linguagem simples.',
  },
  {
    imagem: imgAgentes,
    rotulo: 'Fase 4 · Os agentes de IA',
    titulo: 'Tire dúvidas como numa conversa',
    texto: 'Uma equipe de agentes de IA consulta os dados, roda o modelo e recomenda jogos parecidos. Pergunte "meu preço está alto?" ou "o que mudo para ir melhor?" e veja cada passo que eles deram até a resposta.',
  },
]
</script>

<template>
  <section class="inicio">
    <header class="heroi">
      <div class="faixas" aria-hidden="true">
        <div class="fileira">
          <img v-for="(c, i) in fileiraA" :key="'a' + i" :src="c.src" alt="" loading="lazy" />
        </div>
        <div class="fileira reversa">
          <img v-for="(c, i) in fileiraB" :key="'b' + i" :src="c.src" alt="" loading="lazy" />
        </div>
      </div>
      <span class="scan" aria-hidden="true" />
      <span class="canto c1" /><span class="canto c2" /><span class="canto c3" /><span class="canto c4" />

      <div class="texto">
        <span class="sobre-titulo">Para desenvolvedores que vão lançar na Steam</span>
        <h1>Lance seu jogo com <b class="glitch" data-texto="dados">dados</b>, não no chute</h1>
        <p>
          O <b>STEAM AGENT</b> usa jogos que já foram publicados na Steam para te ajudar <b>antes do lançamento</b>:
          descubra se o preço que você pensou está alinhado com os <b>lançamentos recentes</b> do seu gênero,
          qual a chance de o jogo ser bem avaliado e o que mudar para melhorar. Cada resultado vem explicado.
        </p>

        <ul class="poderes">
          <li v-for="(p, i) in poderes" :key="p.titulo" :style="{ animationDelay: `${0.2 + i * 0.15}s` }">
            <strong>{{ p.titulo }}</strong>
            <small>{{ p.texto }}</small>
          </li>
        </ul>

        <div class="acoes">
          <RouterLink to="/ferramentas/previsao" class="btn btn-verde start">Analisar meu jogo</RouterLink>
          <a href="#jornada" class="btn btn-escuro">Ver a jornada</a>
          <InfoBotao titulo="Sobre as previsões" lado="cima">
            <p>As chances e análises são <b>estimativas estatísticas</b> feitas a partir de jogos que já existem, não uma garantia.</p>
            <p>Qualidade, marketing e o momento do lançamento também pesam e não aparecem nos dados.</p>
            <p>Se a API estiver fora do ar, as telas mostram uma simulação marcada como <b>DEMO</b>.</p>
          </InfoBotao>
        </div>
        <span class="press">Press start</span>
      </div>
    </header>

    <h2 class="secao">Como funciona</h2>
    <Carrossel :slides="comoFunciona" :intervalo="7000" />

    <h2 id="jornada" class="secao">Sua jornada até o lançamento</h2>
    <p class="explica">
      Complete as quatro fases para preparar o lançamento. Cada missão concluída dá XP e desbloqueia uma conquista.
      O progresso fica salvo neste navegador.
    </p>
    <JornadaDev />
  </section>
</template>

<style scoped>
.inicio { display: flex; flex-direction: column; gap: 1.2rem; }

/* Topo com capas de jogos passando ao fundo */
.heroi { position: relative; overflow: hidden; border-radius: 4px; border: 1px solid var(--borda); min-height: 440px; display: flex; align-items: center; }
.faixas { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: center; gap: 14px; transform: rotate(-6deg) scale(1.15); opacity: 0.55; }
.fileira { display: flex; gap: 14px; width: max-content; animation: desliza 60s linear infinite; }
.fileira.reversa { animation-direction: reverse; animation-duration: 70s; }
.fileira img { width: 260px; aspect-ratio: 460 / 215; object-fit: cover; border-radius: 4px; box-shadow: 0 6px 16px rgba(0, 0, 0, 0.6); }
@keyframes desliza { from { transform: translateX(0); } to { transform: translateX(-50%); } }
.heroi::after {
  content: ''; position: absolute; inset: 0;
  background:
    repeating-linear-gradient(0deg, rgba(0, 0, 0, 0.18) 0 1px, transparent 1px 3px),
    linear-gradient(90deg, rgba(12, 19, 28, 0.98) 0%, rgba(12, 19, 28, 0.9) 50%, rgba(12, 19, 28, 0.3) 100%);
}
.scan { position: absolute; left: 0; right: 0; height: 120px; z-index: 1; pointer-events: none; background: linear-gradient(180deg, transparent, rgba(102, 192, 244, 0.07), transparent); animation: varre 6s linear infinite; }
@keyframes varre { from { top: -120px; } to { top: 100%; } }
.canto { position: absolute; z-index: 2; width: 22px; height: 22px; border: 2px solid var(--destaque); filter: drop-shadow(0 0 5px var(--destaque)); }
.c1 { top: 10px; left: 10px; border-right: none; border-bottom: none; }
.c2 { top: 10px; right: 10px; border-left: none; border-bottom: none; }
.c3 { bottom: 10px; left: 10px; border-right: none; border-top: none; }
.c4 { bottom: 10px; right: 10px; border-left: none; border-top: none; }

.heroi .texto { position: relative; z-index: 2; padding: 2.6rem 2.8rem; max-width: 760px; }
.sobre-titulo { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.16em; color: var(--verde); text-shadow: 0 0 8px rgba(164, 208, 7, 0.5); }
.heroi h1 { font-size: 2.4rem; line-height: 1.15; margin: 0.6rem 0 0.9rem; }
.heroi p { color: var(--texto); line-height: 1.65; margin: 0; }
.heroi p b { color: #fff; font-weight: 600; }

.glitch { position: relative; display: inline-block; color: var(--destaque); font-weight: 700; text-shadow: 0 0 16px rgba(102, 192, 244, 0.6); }
.glitch::before, .glitch::after { content: attr(data-texto); position: absolute; inset: 0; }
.glitch::before { color: #f07c7c; clip-path: inset(0 0 60% 0); animation: glitch 3s infinite steps(1); }
.glitch::after { color: var(--verde); clip-path: inset(60% 0 0 0); animation: glitch 3s 0.2s infinite steps(1) reverse; }
@keyframes glitch { 0%, 90%, 100% { transform: none; opacity: 0; } 92% { transform: translate(-3px, 1px); opacity: 1; } 95% { transform: translate(3px, -1px); opacity: 1; } 98% { transform: translate(-1px, 0); opacity: 1; } }

.poderes { list-style: none; margin: 1.3rem 0 0; padding: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; }
.poderes li {
  display: flex; flex-direction: column; gap: 0.2rem; padding: 0.6rem 0.75rem; border-radius: 3px;
  background: rgba(10, 16, 22, 0.7); border: 1px solid #2a3f55; border-left: 3px solid var(--verde);
  animation: entra 0.5s ease-out both;
}
.poderes strong { color: #fff; font-size: 0.88rem; }
.poderes small { color: var(--texto-fraco); font-size: 0.75rem; line-height: 1.35; }
@keyframes entra { from { opacity: 0; transform: translateY(10px); } }

.acoes { display: flex; align-items: center; gap: 0.8rem; margin-top: 1.5rem; flex-wrap: wrap; }
.acoes .btn { text-decoration: none; padding: 0.75rem 1.5rem; text-transform: uppercase; letter-spacing: 0.08em; font-size: 0.85rem; }
.start { box-shadow: 0 0 18px rgba(117, 176, 34, 0.55); animation: chama 2s ease-in-out infinite; }
@keyframes chama { 50% { box-shadow: 0 0 28px rgba(164, 208, 7, 0.8); } }
.press { display: block; margin-top: 1.2rem; font: 700 0.72rem Consolas, monospace; letter-spacing: 0.3em; text-transform: uppercase; color: var(--destaque); animation: pisca 1.1s steps(2) infinite; }
@keyframes pisca { 50% { opacity: 0; } }

.secao { font-size: 1.4rem; margin-top: 1.2rem; padding-left: 0.8rem; border-left: 3px solid var(--destaque); scroll-margin-top: 90px; }
.explica { margin: -0.4rem 0 0; color: var(--texto-fraco); line-height: 1.5; max-width: 820px; }

@media (max-width: 760px) {
  .poderes { grid-template-columns: 1fr; }
  .heroi h1 { font-size: 1.7rem; }
  .heroi .texto { padding: 1.8rem 1.5rem; }
}
@media (prefers-reduced-motion: reduce) { .fileira, .scan, .glitch::before, .glitch::after { animation: none; } }
</style>
