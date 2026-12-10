<script setup>
// Botões de página: ‹ 1 … 4 5 [6] 7 8 … 120 ›
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { formatarNumero } from '@/i18n'

const { t } = useI18n()

const props = defineProps({
  pagina: { type: Number, required: true },
  totalPaginas: { type: Number, required: true },
})
const emit = defineEmits(['update:pagina'])

const itens = computed(() => {
  const { pagina: p, totalPaginas: n } = props
  const paginas = new Set([1, n, p - 2, p - 1, p, p + 1, p + 2].filter((x) => x >= 1 && x <= n))
  const ordenadas = [...paginas].sort((a, b) => a - b)
  const resultado = []
  ordenadas.forEach((x, i) => {
    if (i > 0 && x - ordenadas[i - 1] > 1) resultado.push('…' + x)
    resultado.push(x)
  })
  return resultado
})

const ir = (p) => {
  if (p >= 1 && p <= props.totalPaginas && p !== props.pagina) emit('update:pagina', p)
}
</script>

<template>
  <nav v-if="totalPaginas > 1" class="paginacao" :aria-label="t('busca.paginas')">
    <button class="seta" :disabled="pagina === 1" :title="t('busca.anterior')" @click="ir(pagina - 1)">
      &lsaquo;
    </button>
    <template v-for="item in itens" :key="item">
      <span v-if="typeof item === 'string'" class="reticencias">…</span>
      <button v-else :class="{ atual: item === pagina }" @click="ir(item)">{{ formatarNumero(item) }}</button>
    </template>
    <button class="seta" :disabled="pagina === totalPaginas" :title="t('busca.proxima')" @click="ir(pagina + 1)">
      &rsaquo;
    </button>
  </nav>
</template>

<style scoped>
.paginacao { display: flex; justify-content: center; align-items: center; gap: 0.3rem; flex-wrap: wrap; margin: 1.5rem 0 0.5rem; }
button {
  min-width: 34px; height: 34px; padding: 0 0.6rem; display: grid; place-items: center; cursor: pointer;
  border: 1px solid var(--borda); border-radius: 3px; background: rgba(0, 0, 0, 0.3); color: var(--texto); font-size: 0.85rem;
}
button:hover:not(:disabled):not(.atual) { border-color: var(--destaque); color: #fff; }
button.atual { background: var(--destaque); border-color: var(--destaque); color: #fff; font-weight: 700; cursor: default; }
button:disabled { opacity: 0.35; cursor: not-allowed; }
.reticencias { color: var(--texto-fraco); padding: 0 0.2rem; }
</style>
