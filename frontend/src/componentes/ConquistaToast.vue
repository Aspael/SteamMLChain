<script setup>
// Aviso de "conquista desbloqueada" no canto da tela, ao concluir uma missão da jornada.
import { progresso, xpTotal, xpMaximo } from '@/servicos/conquistas'
</script>

<template>
  <Transition name="conquista">
    <RouterLink v-if="progresso.toast" :key="progresso.toast.chave" to="/inicio" class="conquista" :style="{ '--cor': progresso.toast.cor }" @click="progresso.toast = null">
      <svg class="emblema" viewBox="0 0 60 60" aria-hidden="true">
        <polygon points="30,3 54,16.5 54,43.5 30,57 6,43.5 6,16.5" fill="#0e141b" stroke="currentColor" stroke-width="3" />
        <polygon points="30,11 47,20.5 47,39.5 30,49 13,39.5 13,20.5" fill="currentColor" opacity=".22" />
        <text x="30" y="37" text-anchor="middle">{{ progresso.toast.fase }}</text>
      </svg>
      <div class="texto">
        <small>Conquista desbloqueada</small>
        <strong>{{ progresso.toast.conquista }}</strong>
        <span>+{{ progresso.toast.xp }} XP · {{ xpTotal }}/{{ xpMaximo }} XP na jornada</span>
      </div>
      <i class="brilho" />
    </RouterLink>
  </Transition>
</template>

<style scoped>
.conquista {
  position: fixed; right: 1.2rem; bottom: 1.2rem; z-index: 100; display: flex; align-items: center; gap: 0.9rem;
  width: 330px; padding: 0.8rem 1rem; overflow: hidden; text-decoration: none; color: var(--texto);
  background: linear-gradient(135deg, #2a3f55, #171d25 70%); border: 1px solid #000; border-radius: 4px;
  box-shadow: 0 0 0 1px #3d4f63, 0 12px 32px rgba(0, 0, 0, 0.7), 0 0 24px color-mix(in srgb, var(--cor) 35%, transparent);
}
.emblema { width: 54px; height: 54px; flex-shrink: 0; color: var(--cor); filter: drop-shadow(0 0 8px var(--cor)); animation: gira-entra 0.7s cubic-bezier(0.3, 1.5, 0.5, 1); }
.emblema text { font: 800 20px var(--fonte); fill: #fff; }
@keyframes gira-entra { from { transform: rotate(-120deg) scale(0.3); opacity: 0; } }
.texto { display: flex; flex-direction: column; gap: 0.1rem; line-height: 1.25; }
.texto small { font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.14em; color: var(--texto-fraco); }
.texto strong { color: #fff; font-size: 1rem; font-weight: 600; }
.texto span { font-size: 0.75rem; color: var(--cor); }
.brilho { position: absolute; inset: 0; background: linear-gradient(105deg, transparent 40%, rgba(255, 255, 255, 0.22) 50%, transparent 60%); transform: translateX(-100%); animation: varre 1.2s 0.4s ease-out; pointer-events: none; }
@keyframes varre { to { transform: translateX(100%); } }
.conquista-enter-active { transition: transform 0.45s cubic-bezier(0.2, 1.3, 0.4, 1), opacity 0.3s; }
.conquista-leave-active { transition: transform 0.35s ease-in, opacity 0.35s; }
.conquista-enter-from, .conquista-leave-to { transform: translateY(130%); opacity: 0; }
</style>
