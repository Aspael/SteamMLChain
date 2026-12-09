<script setup>
import { computed, ref, watch } from 'vue'
import { capa, urlImagem } from '@/servicos/dadosDemo'

// Mostra a imagem do jogo (campo `imagem` ou CDN da Steam pelo `appid`).
// Se não houver imagem ou ela falhar, usa uma capa em gradiente com o nome.
const props = defineProps({
  jogo: { type: Object, required: true },
  tipo: { type: String, default: 'header' },
})

// Tentativas em ordem: tipo pedido -> header -> gradiente.
const tentativa = ref(0)
watch(() => props.jogo.id, () => { tentativa.value = 0 })
const src = computed(() => {
  const opcoes = [...new Set([urlImagem(props.jogo, props.tipo), urlImagem(props.jogo, 'header')])].filter(Boolean)
  return opcoes[tentativa.value] ?? null
})
</script>

<template>
  <div class="capa" :style="src ? null : { background: capa(jogo.nome) }">
    <img v-if="src" :src="src" :alt="jogo.nome" loading="lazy" @error="tentativa++" />
    <span v-else class="nome">{{ jogo.nome }}</span>
  </div>
</template>

<style scoped>
.capa { position: relative; aspect-ratio: 460 / 215; overflow: hidden; display: flex; align-items: flex-end; background: #0e141b; }
img { width: 100%; height: 100%; object-fit: cover; display: block; }
.nome {
  padding: 0.7rem; font-size: 1.15rem; font-weight: 700; color: #fff;
  text-transform: uppercase; letter-spacing: 0.04em; text-shadow: 0 2px 6px #000;
}
</style>
