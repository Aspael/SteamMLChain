<script setup>
import Icone from '@/componentes/Icone.vue'

// itens: [{ tipo: 'positivo' | 'negativo' | 'dica' | 'info', icone, titulo, texto }]
defineProps({ itens: { type: Array, required: true } })
</script>

<template>
  <ul class="insights">
    <li v-for="(i, n) in itens" :key="n" :class="i.tipo">
      <span class="icone-insight"><Icone :nome="i.icone" :tamanho="16" /></span>
      <div>
        <strong>{{ i.titulo }}</strong>
        <p>{{ i.texto }}</p>
      </div>
    </li>
  </ul>
</template>

<style scoped>
.insights { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.6rem; }
li { display: flex; gap: 0.7rem; padding: 0.7rem 0.8rem; border-radius: 3px; background: rgba(0, 0, 0, 0.25); border-left: 3px solid var(--cor, var(--destaque)); animation: surge 0.25s ease-out; }
li.positivo { --cor: var(--verde); }
li.negativo { --cor: var(--vermelho); }
li.dica { --cor: var(--laranja); }
li.info { --cor: var(--destaque); }
.icone-insight { display: grid; place-items: center; width: 30px; height: 30px; flex-shrink: 0; border-radius: 50%; color: var(--cor); background: color-mix(in srgb, var(--cor) 15%, transparent); }
strong { color: #fff; font-size: 0.86rem; font-weight: 600; }
p { margin: 0.2rem 0 0; font-size: 0.82rem; line-height: 1.45; }
@keyframes surge { from { opacity: 0; transform: translateY(4px); } }
</style>
