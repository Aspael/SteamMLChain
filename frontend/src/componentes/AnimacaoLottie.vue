<script setup>
// Toca uma animação Lottie (arquivo .json carregado sob demanda).
// carregar: função que devolve o import do .json, ex.: () => import('@/assets/x.json')
// tocando: quando false, a animação fica pausada (economiza CPU nos slides escondidos).
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  carregar: { type: Function, required: true },
  tocando: { type: Boolean, default: true },
  rotulo: { type: String, default: '' },
})

const alvo = ref(null)
let anim
const semMovimento = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

function sincronizar() {
  if (!anim) return
  if (props.tocando && !semMovimento) anim.play()
  else anim.pause()
}

onMounted(async () => {
  const [{ default: lottie }, modulo] = await Promise.all([
    import('lottie-web/build/player/lottie_svg'),
    props.carregar(),
  ])
  if (!alvo.value) return
  anim = lottie.loadAnimation({
    container: alvo.value,
    renderer: 'svg',
    loop: true,
    autoplay: false,
    animationData: modulo.default ?? modulo,
    rendererSettings: { preserveAspectRatio: 'xMidYMid meet' },
  })
  if (semMovimento) anim.goToAndStop(Math.floor(anim.totalFrames / 2), true)
  sincronizar()
})

watch(() => props.tocando, sincronizar)
onBeforeUnmount(() => anim?.destroy())
</script>

<template>
  <div ref="alvo" class="lottie" role="img" :aria-label="rotulo" />
</template>

<style scoped>
.lottie { width: 100%; height: 100%; }
</style>
