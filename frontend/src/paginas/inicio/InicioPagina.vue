<script setup>
import AgentesAoVivo from '@/componentes/AgentesAoVivo.vue'
import Carrossel from '@/componentes/Carrossel.vue'
import imgAgentes from '@/assets/como-funciona/agentes.svg'
import imgDados from '@/assets/como-funciona/dados.svg'
import imgInsights from '@/assets/como-funciona/insights.svg'
import imgModelo from '@/assets/como-funciona/modelo.svg'
import { TOOLS } from '@/paginas/ferramentas/lista'
import { JOGOS_DEMO, urlImagem } from '@/servicos/dadosDemo'

// Capas para a faixa animada do topo (duas fileiras em sentidos opostos; lista duplicada para o loop não ter emenda).
const capas = JOGOS_DEMO.map((j) => ({ nome: j.nome, src: urlImagem(j) }))
const fileiraA = [...capas, ...capas]
const fileiraB = [...capas.slice(6), ...capas.slice(0, 6), ...capas.slice(6), ...capas.slice(0, 6)]

const comoFunciona = [
  {
    imagem: imgDados,
    rotulo: 'Passo 1 · Os dados',
    titulo: 'Milhares de jogos da Steam',
    texto: 'Tudo começa no dataset: para cada jogo temos gêneros, preço, plataformas, ano de lançamento, conquistas e, principalmente, a porcentagem de avaliações positivas dos jogadores.',
  },
  {
    imagem: imgModelo,
    rotulo: 'Passo 2 · O modelo de ML',
    titulo: 'Um Random Forest que aprendeu com eles',
    texto: 'Centenas de árvores de decisão estudaram esses jogos e aprenderam quais características costumam levar a 80% ou mais de avaliações positivas. Cada árvore vota, e o resultado é uma probabilidade.',
  },
  {
    imagem: imgAgentes,
    rotulo: 'Passo 3 · Os agentes',
    titulo: 'Uma equipe de IA dividindo o trabalho',
    texto: 'O Atlas recebe o seu pedido e chama o especialista certo: o Scout para consultar dados, o Oráculo para rodar o modelo e o Nexus para recomendar jogos. O orquestrador mostra cada passo ao vivo.',
  },
  {
    imagem: imgInsights,
    rotulo: 'Passo 4 · Os insights',
    titulo: 'Resultado explicado, não só um número',
    texto: 'Você vê o que pesou a favor e contra, simulações do tipo "e se eu mudar isso?" e ainda pode perguntar no chat sobre o próprio resultado.',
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
      <div class="texto">
        <span class="sobre-titulo">Machine Learning + Agentes de IA</span>
        <h1>Entenda o que faz um jogo ser <b>bem avaliado</b> na Steam</h1>
        <p>
          O <b>STEAM AGENT</b> junta um dataset de jogos da Steam, um modelo de Machine Learning e uma equipe de agentes de IA
          para responder perguntas como <i>"meu RPG indie de R$ 40 tem chance de agradar?"</i>,
          <i>"qual desses dois jogos tem números melhores?"</i> ou <i>"gostei de Hades, o que mais jogar?"</i>
        </p>
        <div class="acoes">
          <RouterLink to="/ferramentas" class="btn btn-verde">Ver ferramentas</RouterLink>
          <RouterLink to="/jogos" class="btn btn-escuro">Explorar jogos</RouterLink>
        </div>
      </div>
    </header>

    <h2 class="secao">Como funciona</h2>
    <Carrossel :slides="comoFunciona" :intervalo="7000" />

    <h2 class="secao">O que você pode fazer</h2>
    <div class="ferramentas">
      <RouterLink v-for="f in TOOLS" :key="f.rota" :to="f.rota" class="ferramenta cartao" :style="{ '--cor': f.cor }">
        <div class="imagem"><img :src="f.imagem" :alt="f.nome" /></div>
        <div class="dados">
          <strong>{{ f.nome }}</strong>
          <small>{{ f.resumo }}</small>
          <span class="abrir">Abrir ›</span>
        </div>
      </RouterLink>
    </div>

    <h2 class="secao">Conheça os agentes</h2>
    <p class="explica">
      Veja a equipe trabalhando: cada exemplo mostra uma pergunta, quem o <b>Atlas</b> chama e o que cada agente faz até a resposta.
      Clique em um agente para ver o exemplo dele.
    </p>
    <AgentesAoVivo />

    <p class="nota">
      As previsões são estimativas estatísticas baseadas em jogos que já existem, não uma garantia.
      Se a API estiver fora do ar, as telas mostram uma simulação marcada como <span class="selo-demo">DEMO</span>.
    </p>
  </section>
</template>

<style scoped>
.inicio { display: flex; flex-direction: column; gap: 1.2rem; }

/* Topo com capas de jogos passando ao fundo */
.heroi { position: relative; overflow: hidden; border-radius: 6px; border: 1px solid var(--borda); min-height: 360px; display: flex; align-items: center; }
.faixas { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: center; gap: 14px; transform: rotate(-6deg) scale(1.15); opacity: 0.55; }
.fileira { display: flex; gap: 14px; width: max-content; animation: desliza 60s linear infinite; }
.fileira.reversa { animation-direction: reverse; animation-duration: 70s; }
.fileira img { width: 260px; aspect-ratio: 460 / 215; object-fit: cover; border-radius: 4px; box-shadow: 0 6px 16px rgba(0, 0, 0, 0.6); }
@keyframes desliza { from { transform: translateX(0); } to { transform: translateX(-50%); } }
.heroi::after {
  content: ''; position: absolute; inset: 0;
  background: linear-gradient(90deg, rgba(14, 22, 32, 0.97) 0%, rgba(14, 22, 32, 0.9) 45%, rgba(14, 22, 32, 0.35) 100%);
}
.heroi .texto { position: relative; z-index: 1; padding: 2.5rem; max-width: 720px; }
.sobre-titulo { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.16em; color: var(--destaque); }
.heroi h1 { font-size: 2.2rem; line-height: 1.2; margin: 0.6rem 0 0.9rem; }
.heroi h1 b { color: var(--destaque); font-weight: 600; }
.heroi p { color: var(--texto); line-height: 1.65; margin: 0; }
.heroi i { color: #fff; }
.acoes { display: flex; gap: 0.8rem; margin-top: 1.5rem; flex-wrap: wrap; }
.acoes .btn { text-decoration: none; padding: 0.7rem 1.4rem; }

.secao { font-size: 1.4rem; margin-top: 1.2rem; padding-left: 0.8rem; border-left: 3px solid var(--destaque); }
.explica { margin: -0.4rem 0 0; color: var(--texto-fraco); line-height: 1.5; max-width: 820px; }
.explica b { color: var(--texto); }

/* Ferramentas com ilustração */
.ferramentas { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }
.ferramenta { display: flex; flex-direction: column; overflow: hidden; padding: 0; text-decoration: none; color: inherit; transition: transform 0.2s, box-shadow 0.2s, border-color 0.2s; }
.ferramenta .imagem { overflow: hidden; border-bottom: 3px solid var(--cor); }
.ferramenta img { display: block; width: 100%; aspect-ratio: 2 / 1; transition: transform 0.4s; }
.ferramenta:hover { transform: translateY(-4px); border-color: var(--cor); box-shadow: 0 12px 28px rgba(0, 0, 0, 0.5); }
.ferramenta:hover img { transform: scale(1.06); }
.ferramenta .dados { flex: 1; display: flex; flex-direction: column; gap: 0.35rem; padding: 0.9rem 1rem 1rem; }
.ferramenta strong { color: #fff; font-weight: 600; font-size: 1rem; }
.ferramenta small { color: var(--texto-fraco); font-size: 0.8rem; line-height: 1.45; }
.abrir { margin-top: auto; padding-top: 0.4rem; color: var(--cor); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; }

.nota { font-size: 0.8rem; color: var(--texto-fraco); margin-top: 0.5rem; }

@media (max-width: 1000px) { .ferramentas { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 560px) {
  .ferramentas { grid-template-columns: 1fr; }
  .heroi h1 { font-size: 1.6rem; }
  .heroi .texto { padding: 1.5rem; }
}
@media (prefers-reduced-motion: reduce) { .fileira { animation: none; } }
</style>
