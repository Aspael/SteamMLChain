<script setup>
// Mapa de fases da jornada do desenvolvedor (estilo seleção de fases de jogo), com nível, XP e missões.
import { computed } from 'vue'
import { MISSOES, nivel, progresso, proximaMissao, reiniciarJornada, xpMaximo, xpTotal } from '@/servicos/conquistas'

const estadoDe = (m) => (progresso.feitas.includes(m.id) ? 'feita' : proximaMissao.value?.id === m.id ? 'proxima' : 'pendente')
// Quanto da trilha entre as fases está "acesa": até a última fase concluída em sequência.
const trilha = computed(() => {
  const i = MISSOES.findIndex((m) => !progresso.feitas.includes(m.id))
  const feitasSeguidas = i < 0 ? MISSOES.length : i
  return feitasSeguidas <= 1 ? 0 : ((feitasSeguidas - 1) / (MISSOES.length - 1)) * 100
})
const completa = computed(() => progresso.feitas.length === MISSOES.length)
const porcentagemXp = computed(() => (xpTotal.value / xpMaximo) * 100)
</script>

<template>
  <section class="jornada">
    <span class="canto c1" /><span class="canto c2" /><span class="canto c3" /><span class="canto c4" />

    <!-- HUD do jogador -->
    <header class="hud">
      <div class="nivel">
        <small>Nível</small>
        <strong>{{ nivel.numero }}</strong>
      </div>
      <div class="xp">
        <div class="xp-topo">
          <span class="titulo-nivel">{{ nivel.titulo }}</span>
          <span class="xp-num">{{ xpTotal }} / {{ xpMaximo }} XP</span>
        </div>
        <div class="barra-xp">
          <i :style="{ width: porcentagemXp + '%' }" />
          <span v-for="n in 19" :key="n" class="marca" :style="{ left: n * 5 + '%' }" />
        </div>
      </div>
      <div class="missoes-cont">
        <strong>{{ progresso.feitas.length }}/{{ MISSOES.length }}</strong>
        <small>Missões</small>
      </div>
    </header>

    <div v-if="completa" class="vitoria">
      <span class="glitch" data-texto="PRONTO PARA LANÇAR">PRONTO PARA LANÇAR</span>
      <small>Você usou todas as ferramentas. Agora é com você: boa sorte no lançamento!</small>
    </div>

    <!-- Mapa de fases -->
    <div class="mapa">
      <div class="trilho"><i :style="{ width: trilha + '%' }" /></div>
      <article v-for="m in MISSOES" :key="m.id" class="fase" :class="estadoDe(m)" :style="{ '--cor': m.cor }">
        <div class="no">
          <svg viewBox="0 0 80 80" aria-hidden="true">
            <polygon class="hex-fora" points="40,4 72,22 72,58 40,76 8,58 8,22" />
            <polygon class="hex-dentro" points="40,14 63,27 63,53 40,66 17,53 17,27" />
            <text x="40" y="49" text-anchor="middle">{{ m.fase }}</text>
          </svg>
          <span v-if="estadoDe(m) === 'proxima'" class="onda" />
        </div>
        <span class="status">
          {{ estadoDe(m) === 'feita' ? 'Concluída' : estadoDe(m) === 'proxima' ? 'Próxima missão' : `Fase ${m.fase}` }}
        </span>
        <div class="carta">
          <h3>{{ m.titulo }}</h3>
          <p>{{ m.descricao }}</p>
          <div class="objetivo"><small>Objetivo</small>{{ m.acao }}</div>
          <div class="rodape">
            <span class="xp-fase">+{{ m.xp }} XP</span>
            <RouterLink :to="m.rota" class="jogar">{{ estadoDe(m) === 'feita' ? 'Jogar de novo' : 'Jogar' }}</RouterLink>
          </div>
        </div>
      </article>
    </div>

    <button v-if="progresso.feitas.length" type="button" class="reiniciar" @click="reiniciarJornada">Reiniciar progresso</button>
  </section>
</template>

<style scoped>
.jornada {
  position: relative; padding: 1.6rem; border-radius: 4px;
  background:
    repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.018) 0 1px, transparent 1px 3px),
    linear-gradient(rgba(102, 192, 244, 0.05) 1px, transparent 1px) 0 0 / 32px 32px,
    linear-gradient(90deg, rgba(102, 192, 244, 0.05) 1px, transparent 1px) 0 0 / 32px 32px,
    radial-gradient(ellipse at top, #1d3349, #0c141d 70%);
  border: 1px solid #2a3f55; box-shadow: inset 0 0 60px rgba(0, 0, 0, 0.6);
}
/* Cantos de HUD */
.canto { position: absolute; width: 18px; height: 18px; border: 2px solid var(--destaque); filter: drop-shadow(0 0 4px var(--destaque)); }
.c1 { top: -1px; left: -1px; border-right: none; border-bottom: none; }
.c2 { top: -1px; right: -1px; border-left: none; border-bottom: none; }
.c3 { bottom: -1px; left: -1px; border-right: none; border-top: none; }
.c4 { bottom: -1px; right: -1px; border-left: none; border-top: none; }

/* HUD */
.hud { display: flex; align-items: center; gap: 1.4rem; margin-bottom: 1.8rem; }
.nivel { display: grid; place-items: center; width: 64px; height: 64px; border: 2px solid var(--destaque); border-radius: 6px; background: rgba(102, 192, 244, 0.08); box-shadow: 0 0 16px rgba(102, 192, 244, 0.35), inset 0 0 12px rgba(102, 192, 244, 0.2); }
.nivel small { font-size: 0.6rem; letter-spacing: 0.16em; text-transform: uppercase; color: var(--destaque); margin-top: 0.4rem; }
.nivel strong { font-size: 1.7rem; line-height: 1; color: #fff; text-shadow: 0 0 10px var(--destaque); margin-top: -0.6rem; }
.xp { flex: 1; }
.xp-topo { display: flex; justify-content: space-between; margin-bottom: 0.4rem; }
.titulo-nivel { color: #fff; font-size: 1.05rem; letter-spacing: 0.04em; }
.xp-num { font-family: Consolas, monospace; color: var(--verde); font-size: 0.85rem; }
.barra-xp { position: relative; height: 14px; background: #0a1016; border: 1px solid #000; border-radius: 2px; box-shadow: inset 0 1px 4px #000; overflow: hidden; }
.barra-xp i {
  position: absolute; inset: 0 auto 0 0; transition: width 0.9s cubic-bezier(0.3, 1.2, 0.5, 1);
  background: linear-gradient(90deg, #5c7e10, #a4d007); box-shadow: 0 0 12px rgba(164, 208, 7, 0.7);
}
.barra-xp i::after { content: ''; position: absolute; inset: 0; background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.45), transparent); width: 40%; animation: corre 2.2s linear infinite; }
@keyframes corre { from { transform: translateX(-100%); } to { transform: translateX(300%); } }
.marca { position: absolute; top: 0; bottom: 0; width: 1px; background: rgba(0, 0, 0, 0.55); }
.missoes-cont { display: flex; flex-direction: column; align-items: center; }
.missoes-cont strong { font-size: 1.5rem; color: #fff; font-weight: 400; }
.missoes-cont small { font-size: 0.62rem; letter-spacing: 0.16em; text-transform: uppercase; color: var(--texto-fraco); }

/* Vitória */
.vitoria { display: flex; flex-direction: column; align-items: center; gap: 0.3rem; margin: -0.6rem 0 1.4rem; text-align: center; }
.vitoria small { color: var(--texto-fraco); }
.glitch { position: relative; font-size: 1.8rem; font-weight: 800; letter-spacing: 0.14em; color: #fff; text-shadow: 0 0 14px var(--verde); }
.glitch::before, .glitch::after { content: attr(data-texto); position: absolute; inset: 0; overflow: hidden; }
.glitch::before { color: #66c0f4; animation: glitch 2.4s infinite steps(1); clip-path: inset(0 0 55% 0); }
.glitch::after { color: #f07c7c; animation: glitch 2.4s 0.15s infinite steps(1) reverse; clip-path: inset(55% 0 0 0); }
@keyframes glitch { 0%, 88%, 100% { transform: none; } 90% { transform: translate(-3px, 1px); } 93% { transform: translate(3px, -1px); } 96% { transform: translate(-1px, 0); } }

/* Mapa */
.mapa { position: relative; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }
.trilho { position: absolute; top: 38px; left: 12.5%; right: 12.5%; height: 4px; background: #1a2633; border-radius: 2px; }
.trilho i {
  display: block; height: 100%; border-radius: 2px; transition: width 1s ease-out;
  background: repeating-linear-gradient(90deg, #a4d007 0 14px, #66c0f4 14px 28px); background-size: 56px 100%;
  box-shadow: 0 0 10px rgba(164, 208, 7, 0.8); animation: energia 0.9s linear infinite;
}
@keyframes energia { to { background-position: 56px 0; } }

.fase { position: relative; display: flex; flex-direction: column; align-items: center; gap: 0.5rem; }
.no { position: relative; width: 80px; height: 80px; z-index: 1; }
.no svg { width: 100%; height: 100%; overflow: visible; }
.hex-fora { fill: #0e141b; stroke: #3d4f63; stroke-width: 3; transition: stroke 0.3s; }
.hex-dentro { fill: #1a2633; transition: fill 0.3s; }
.no text { font: 800 26px var(--fonte); fill: #5b6875; }
.feita .hex-fora { stroke: var(--cor); filter: drop-shadow(0 0 8px var(--cor)); }
.feita .hex-dentro { fill: var(--cor); }
.feita .no text { fill: #0e141b; }
.proxima .hex-fora { stroke: var(--cor); stroke-dasharray: 10 6; animation: gira-borda 3s linear infinite; }
.proxima .no text { fill: #fff; }
@keyframes gira-borda { to { stroke-dashoffset: -64; } }
.onda { position: absolute; inset: 6px; border-radius: 50%; border: 2px solid var(--cor); animation: onda 1.6s ease-out infinite; }
@keyframes onda { from { transform: scale(0.8); opacity: 0.9; } to { transform: scale(1.6); opacity: 0; } }
.fase:hover .no { animation: pulo 0.5s ease; }
@keyframes pulo { 40% { transform: translateY(-8px); } }

.status { font-size: 0.68rem; font-weight: 700; letter-spacing: 0.16em; text-transform: uppercase; color: #5b6875; }
.feita .status { color: var(--cor); }
.proxima .status { color: #fff; animation: pisca 1s steps(2) infinite; }
@keyframes pisca { 50% { opacity: 0.35; } }

.carta {
  width: 100%; flex: 1; display: flex; flex-direction: column; gap: 0.5rem; padding: 1rem; border-radius: 4px;
  background: rgba(10, 16, 22, 0.75); border: 1px solid #2a3f55; border-top: 3px solid #3d4f63;
  transition: transform 0.2s, border-color 0.2s, box-shadow 0.2s;
}
.fase:hover .carta, .proxima .carta { border-color: var(--cor); box-shadow: 0 0 18px color-mix(in srgb, var(--cor) 25%, transparent); }
.fase:hover .carta { transform: translateY(-3px); }
.feita .carta { border-top-color: var(--cor); }
.carta h3 { font-size: 1rem; color: #fff; }
.carta p { margin: 0; font-size: 0.8rem; line-height: 1.45; color: var(--texto-fraco); }
.objetivo { font-size: 0.78rem; color: var(--texto); padding: 0.4rem 0.55rem; background: rgba(255, 255, 255, 0.04); border-left: 2px solid var(--cor); border-radius: 2px; }
.objetivo small { display: block; font-size: 0.6rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--cor); }
.rodape { margin-top: auto; display: flex; align-items: center; justify-content: space-between; padding-top: 0.3rem; }
.xp-fase { font-family: Consolas, monospace; font-size: 0.82rem; color: var(--verde); }
.jogar {
  padding: 0.4rem 0.9rem; border-radius: 2px; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; text-decoration: none;
  color: #0e141b; background: var(--cor); box-shadow: 0 0 10px color-mix(in srgb, var(--cor) 50%, transparent); transition: filter 0.15s, transform 0.15s;
}
.jogar:hover { filter: brightness(1.2); transform: scale(1.05); }
.feita .jogar { background: transparent; color: var(--cor); border: 1px solid var(--cor); box-shadow: none; }

.reiniciar { display: block; margin: 1.2rem auto 0; background: none; border: none; color: #5b6875; font-size: 0.75rem; cursor: pointer; text-decoration: underline; }
.reiniciar:hover { color: var(--texto); }

@media (max-width: 900px) {
  .mapa { grid-template-columns: 1fr 1fr; }
  .trilho { display: none; }
}
@media (max-width: 560px) {
  .mapa { grid-template-columns: 1fr; }
  .hud { flex-wrap: wrap; }
}
</style>
