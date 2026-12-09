<script setup>
// Carrossel com troca automática, setas, marcadores e barra de progresso.
// slides: [{ lottie | imagem, rotulo, titulo, texto }] (lottie = função que importa o .json da animação)
import { onBeforeUnmount, onMounted, ref } from 'vue'
import AnimacaoLottie from '@/componentes/AnimacaoLottie.vue'

const props = defineProps({
  slides: { type: Array, required: true },
  intervalo: { type: Number, default: 6000 },
})

const atual = ref(0)
const pausado = ref(false)
const ciclo = ref(0) // muda a cada troca para reiniciar a barra de progresso
let timer

function ir(i) {
  atual.value = (i + props.slides.length) % props.slides.length
  ciclo.value++
  reiniciar()
}

function reiniciar() {
  clearInterval(timer)
  timer = setInterval(() => {
    if (!pausado.value) ir(atual.value + 1)
  }, props.intervalo)
}

onMounted(reiniciar)
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <div class="carrossel cartao" @mouseenter="pausado = true" @mouseleave="pausado = false">
    <div class="trilho" :style="{ transform: `translateX(-${atual * 100}%)` }">
      <article v-for="(s, i) in slides" :key="i" class="slide" :aria-hidden="i !== atual">
        <div class="imagem">
          <AnimacaoLottie v-if="s.lottie" :carregar="s.lottie" :tocando="i === atual" :rotulo="s.titulo" />
          <img v-else :src="s.imagem" :alt="s.titulo" />
        </div>
        <div class="texto">
          <span class="rotulo">{{ s.rotulo }}</span>
          <h3>{{ s.titulo }}</h3>
          <p>{{ s.texto }}</p>
        </div>
      </article>
    </div>

    <button type="button" class="seta esq" aria-label="Anterior" @click="ir(atual - 1)">‹</button>
    <button type="button" class="seta dir" aria-label="Próximo" @click="ir(atual + 1)">›</button>

    <div class="rodape">
      <button
        v-for="(s, i) in slides" :key="i" type="button" class="marcador" :class="{ ativo: i === atual }"
        @click="ir(i)"
      >
        <span class="numero">{{ i + 1 }}</span>
        <span class="nome">{{ s.titulo }}</span>
        <span class="progresso"><i v-if="i === atual" :key="ciclo" :class="{ parado: pausado }" :style="{ animationDuration: intervalo + 'ms' }" /></span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.carrossel { position: relative; overflow: hidden; padding: 0; }
.trilho { display: flex; transition: transform 0.6s cubic-bezier(0.65, 0, 0.35, 1); }
.slide { flex: 0 0 100%; display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); align-items: center; gap: 2rem; padding: 1.8rem 4rem 1rem; }
.imagem { aspect-ratio: 400 / 260; border-radius: 16px; overflow: hidden; padding: 0.8rem; background: linear-gradient(160deg, #eef4fa, #d7e4f0); box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45); }
.imagem img { display: block; width: 100%; height: 100%; object-fit: contain; }
.rotulo { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.15em; color: var(--destaque); }
.texto h3 { font-size: 1.5rem; margin: 0.4rem 0 0.7rem; }
.texto p { margin: 0; line-height: 1.65; color: var(--texto); }

.seta {
  position: absolute; top: 42%; transform: translateY(-50%); width: 40px; height: 40px; border-radius: 50%;
  border: 1px solid #3d4f63; background: rgba(14, 20, 27, 0.75); color: #fff; font-size: 1.6rem; line-height: 1; cursor: pointer;
  transition: background 0.15s, border-color 0.15s;
}
.seta:hover { background: var(--destaque); border-color: var(--destaque); }
.seta.esq { left: 0.8rem; } .seta.dir { right: 0.8rem; }

.rodape { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: 0.6rem; padding: 0.6rem 4rem 1.3rem; }
.marcador { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; background: none; border: none; padding: 0; color: var(--texto-fraco); cursor: pointer; text-align: left; font-size: 0.8rem; }
.numero { display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; border: 1px solid #3d4f63; font-size: 0.72rem; }
.marcador.ativo { color: #fff; }
.marcador.ativo .numero { background: var(--destaque); border-color: var(--destaque); color: #fff; }
.nome { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.progresso { flex-basis: 100%; height: 3px; background: #0e141b; border-radius: 2px; overflow: hidden; }
.progresso i { display: block; height: 100%; background: var(--destaque); animation: enche linear forwards; }
.progresso i.parado { animation-play-state: paused; }
@keyframes enche { from { width: 0; } to { width: 100%; } }

@media (max-width: 800px) {
  .slide { grid-template-columns: 1fr; padding: 1.2rem 1.2rem 0.5rem; gap: 1rem; }
  .seta { display: none; }
  .rodape { padding: 0.6rem 1.2rem 1.2rem; }
  .nome { display: none; }
}
</style>
